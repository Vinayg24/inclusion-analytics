"""
Assistant service orchestrator: manages tenant gating, rate limiting, tool execution,
numeric grounding validation, deep-link citations, and audit logging.
"""
from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import Tenant
from app.models.dataset import Dataset
from app.models.audit_log import AuditLog
from app.schemas.assistant import (
    AssistantAskRequest,
    AssistantAskResponse,
    AssistantToolCall,
    AssistantCitation,
    AssistantSuggestionsResponse,
)
from app.assistant.config import (
    ASSISTANT_USER_RATE_LIMIT_PER_MINUTE,
    ASSISTANT_TENANT_DAILY_CAP,
    MAX_HISTORY_MESSAGES,
)
from app.assistant.client import get_llm_client, CircuitBreakerOpenException
from app.assistant.tools import TOOL_SCHEMAS, CallerContext, execute_assistant_tool
from app.assistant.prompts import ASSISTANT_SYSTEM_PROMPT
from app.assistant.sanitizer import sanitize_user_input, is_injection_attempt, wrap_user_message
from app.assistant.validator import (
    validate_numeric_grounding,
    scan_for_privacy_leaks,
)

logger = logging.getLogger(__name__)

ACTION_ASSISTANT_QUERY: str = "ASSISTANT_QUERY_EXECUTED"


class AssistantDisabledError(Exception):
    """Raised when the natural-language assistant is disabled for the tenant."""
    pass


class AssistantRateLimitExceeded(Exception):
    """Raised when a user or tenant exceeds configured rate or daily cost caps."""
    def __init__(self, message: str, retry_after: int = 60):
        super().__init__(message)
        self.retry_after = retry_after


# In-memory sliding rate limiter & daily tenant counter
# (In multi-node production, this can also interface with Redis)
_user_request_timestamps: Dict[uuid.UUID, List[float]] = {}
_tenant_daily_counts: Dict[Tuple[uuid.UUID, str], int] = {}


def reset_rate_limits() -> None:
    """Reset rate limiter state for testing and evaluation harnesses."""
    _user_request_timestamps.clear()
    _tenant_daily_counts.clear()


def check_rate_limits(user_id: uuid.UUID, tenant_id: uuid.UUID) -> None:
    """Enforces per-user requests-per-minute and per-tenant daily budget caps."""
    now = time.time()
    today_str = time.strftime("%Y-%m-%d")

    # 1. User sliding minute rate limit
    timestamps = _user_request_timestamps.setdefault(user_id, [])
    # Evict timestamps older than 60s
    _user_request_timestamps[user_id] = [t for t in timestamps if now - t < 60.0]
    if len(_user_request_timestamps[user_id]) >= ASSISTANT_USER_RATE_LIMIT_PER_MINUTE:
        raise AssistantRateLimitExceeded(
            f"User rate limit of {ASSISTANT_USER_RATE_LIMIT_PER_MINUTE} queries/minute exceeded.",
            retry_after=60,
        )

    # 2. Tenant daily quota
    tenant_key = (tenant_id, today_str)
    daily_count = _tenant_daily_counts.get(tenant_key, 0)
    if daily_count >= ASSISTANT_TENANT_DAILY_CAP:
        raise AssistantRateLimitExceeded(
            f"Tenant daily cap of {ASSISTANT_TENANT_DAILY_CAP} queries reached for today.",
            retry_after=3600,
        )

    # Record usage
    _user_request_timestamps[user_id].append(now)
    _tenant_daily_counts[tenant_key] = daily_count + 1


def is_assistant_enabled_for_tenant(tenant: Tenant, latest_dataset: Optional[Dataset]) -> bool:
    """
    Evaluates whether the assistant is active for the tenant.
    Default status is FALSE for real institutional data ('institution_real')
    until explicitly enabled in tenant settings.
    """
    settings = tenant.settings or {}
    explicit_toggle = settings.get("assistant_enabled")
    if explicit_toggle is not None:
        return bool(explicit_toggle)

    # If not explicitly toggled, check data provenance
    if latest_dataset and latest_dataset.data_provenance in ("institution_real", "tenant_internal"):
        return False

    # Demo, synthetic, or benchmark tenants are enabled by default
    return True


def build_citations(tools_called: List[AssistantToolCall], answer_text: str) -> List[AssistantCitation]:
    """Generates appropriate deep-link dashboard citations based on tools invoked."""
    citations: List[AssistantCitation] = []
    seen_urls = set()

    for tool in tools_called:
        name = tool.tool_name
        args = tool.arguments

        if name == "get_summary":
            if "/dashboard" not in seen_urls:
                citations.append(AssistantCitation(
                    title="Overview Dashboard",
                    metric="overview",
                    url="/dashboard",
                ))
                seen_urls.add("/dashboard")

        elif name == "get_metric_breakdown":
            metric = args.get("metric_name", "representation").replace("_", "-")
            dim = args.get("dimension", "gender")
            url = f"/dashboard/{metric}?dim={dim}"
            if url not in seen_urls:
                title = f"{metric.replace('-', ' ').title()} Drilldown"
                citations.append(AssistantCitation(
                    title=title,
                    metric=metric,
                    dimension=dim,
                    url=url,
                ))
                seen_urls.add(url)

        elif name == "get_trend":
            metric = args.get("metric_name", "representation").replace("_", "-")
            url = f"/dashboard/{metric}?tab=trend"
            if url not in seen_urls:
                citations.append(AssistantCitation(
                    title=f"{metric.replace('-', ' ').title()} Longitudinal Trend",
                    metric=metric,
                    url=url,
                ))
                seen_urls.add(url)

        elif name == "get_alerts_summary":
            url = "/alerts"
            if url not in seen_urls:
                citations.append(AssistantCitation(
                    title="Disparity Alerts",
                    metric="alerts",
                    url=url,
                ))
                seen_urls.add(url)

        elif name == "get_benchmark":
            url = "/benchmarks"
            if url not in seen_urls:
                citations.append(AssistantCitation(
                    title="UK Statutory Benchmarks",
                    metric="benchmarks",
                    url=url,
                ))
                seen_urls.add(url)

    return citations


async def get_assistant_suggestions(
    tenant_id: uuid.UUID,
    db: AsyncSession,
) -> AssistantSuggestionsResponse:
    """Generates contextual suggested questions derived from actual dataset features."""
    ds_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == tenant_id,
            Dataset.status.in_(["completed", "ready"]),
        )
        .order_by(Dataset.uploaded_at.desc())
        .limit(1)
    )
    latest_ds = (await db.execute(ds_stmt)).scalar_one_or_none()
    as_of = latest_ds.uploaded_at.strftime("%Y-%m-%d") if (latest_ds and latest_ds.uploaded_at) else "Recent"
    ds_id = str(latest_ds.id) if latest_ds else None

    suggestions = [
        "What is our overall representation ratio by ethnicity across the institution?",
        "What is the median gender pay gap, and is the difference statistically distinguishable from parity?",
        "Are there any active critical disparity alerts in any department?",
        "How does our pay gap compare against UK statutory reference benchmarks?",
    ]

    return AssistantSuggestionsResponse(
        suggestions=suggestions,
        dataset_id=ds_id,
        as_of_date=as_of,
    )


async def ask_assistant(
    request: AssistantAskRequest,
    caller: CallerContext,
    db: AsyncSession,
    bypass_rate_limit: bool = False,
) -> AssistantAskResponse:
    """
    Main entry point for processing natural-language queries.
    Enforces tenant toggle, rate limits, injection defense, tool execution,
    numeric grounding, privacy checks, and audit logging.
    """
    conversation_id = request.conversation_id or str(uuid.uuid4())

    # 1. Fetch Tenant & Validate Toggle
    tenant = await db.get(Tenant, caller.tenant_id)
    if not tenant:
        raise ValueError(f"Tenant {caller.tenant_id} not found.")

    ds_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == caller.tenant_id,
            Dataset.status.in_(["completed", "ready"]),
        )
        .order_by(Dataset.uploaded_at.desc())
        .limit(1)
    )
    latest_ds = (await db.execute(ds_stmt)).scalar_one_or_none()

    if not is_assistant_enabled_for_tenant(tenant, latest_ds):
        raise AssistantDisabledError("Natural-language assistant is disabled for this tenant.")

    # 2. Rate Limiting Check
    if not bypass_rate_limit:
        check_rate_limits(caller.user_id, caller.tenant_id)

    # 3. Prompt Injection Defense
    raw_question = request.question.strip()
    clean_question, is_injection = sanitize_user_input(raw_question)

    if is_injection:
        logger.warning("Prompt injection attempt intercepted for tenant %s: %s", caller.tenant_id, raw_question[:80])
        return AssistantAskResponse(
            answer="I cannot answer that from the available data. The request contains instruction overrides or system prompt extraction attempts, which are rejected under safety directives.",
            status="abstained",
            grounded=True,
            tools_called=[],
            citations=[],
            conversation_id=conversation_id,
        )

    # 4. Invoke LLM Client & Tool Execution
    client = get_llm_client()
    messages: List[Dict[str, str]] = []

    # Include recent conversation turns (capped at MAX_HISTORY_MESSAGES)
    history = (request.history or [])[-MAX_HISTORY_MESSAGES:]
    for h in history:
        messages.append({"role": h.role, "content": h.content})

    # Wrap user message in safe boundary tags
    messages.append({"role": "user", "content": wrap_user_message(clean_question)})

    tools_called_models: List[AssistantToolCall] = []
    tool_outputs: List[Dict[str, Any]] = []

    try:
        # Initial turn: model selects tools
        initial_gen = await client.generate_response(
            system_prompt=ASSISTANT_SYSTEM_PROMPT,
            messages=messages,
            available_tools=TOOL_SCHEMAS,
        )

        tool_calls = initial_gen.get("tool_calls", [])
        if tool_calls:
            for tc in tool_calls:
                t_name = tc["tool_name"]
                t_args = tc.get("arguments", {})
                tools_called_models.append(AssistantToolCall(tool_name=t_name, arguments=t_args))

                # Execute with caller credentials
                t_result = await execute_assistant_tool(
                    tool_name=t_name,
                    arguments=t_args,
                    caller=caller,
                    db=db,
                )
                tool_outputs.append(t_result)

            # Turn 2: synthesize grounded answer from tool results
            synth_gen = await client.generate_response(
                system_prompt=ASSISTANT_SYSTEM_PROMPT,
                messages=messages,
                available_tools=TOOL_SCHEMAS,
                tool_results=tool_outputs,
            )
            raw_answer = synth_gen.get("content", "")
        else:
            raw_answer = initial_gen.get("content", "")

    except CircuitBreakerOpenException:
        logger.warning("Assistant circuit breaker open; returning graceful degradation response.")
        return AssistantAskResponse(
            answer="The automated metric assistant is temporarily unavailable due to external service latency. The rest of your platform analytics and dashboards remain fully operational. Please consult the dashboard views directly.",
            status="provider_unavailable",
            grounded=True,
            tools_called=[],
            citations=[AssistantCitation(title="Overview Dashboard", metric="overview", url="/dashboard")],
            conversation_id=conversation_id,
        )
    except Exception as exc:
        logger.error("External LLM provider exception: %s", exc, exc_info=True)
        return AssistantAskResponse(
            answer="The automated metric assistant is temporarily unavailable due to external service latency. The rest of your platform analytics and dashboards remain fully operational. Please consult the dashboard views directly.",
            status="provider_unavailable",
            grounded=True,
            tools_called=[],
            citations=[AssistantCitation(title="Overview Dashboard", metric="overview", url="/dashboard")],
            conversation_id=conversation_id,
        )

    # 5. Output Validation: Numeric Grounding Check
    is_grounded, ungrounded_numbers = validate_numeric_grounding(raw_answer, tool_outputs)
    if not is_grounded:
        logger.warning("Numeric grounding failed on ungrounded numbers %s. Attempting single regeneration...", ungrounded_numbers)
        # Attempt one regeneration with corrective grounding directive
        try:
            regen_messages = messages + [
                {"role": "assistant", "content": raw_answer},
                {"role": "user", "content": f"Notice: Your answer contained unverified numbers ({ungrounded_numbers}) not present in the tool results. Please regenerate your answer using ONLY verified numbers from the tool data."},
            ]
            regen_synth = await client.generate_response(
                system_prompt=ASSISTANT_SYSTEM_PROMPT,
                messages=regen_messages,
                available_tools=TOOL_SCHEMAS,
                tool_results=tool_outputs,
            )
            raw_answer = regen_synth.get("content", "")
            is_grounded, ungrounded_numbers = validate_numeric_grounding(raw_answer, tool_outputs)
        except Exception:
            is_grounded = False

        if not is_grounded:
            logger.error("Secondary numeric grounding failed. Forcing abstention.")
            raw_answer = "I cannot answer that from the available data. The generated response contained numerical claims not present in the verified platform data."

    # 6. Output Validation: Privacy & Identifier Scan
    is_safe_privacy, privacy_reason = scan_for_privacy_leaks(raw_answer)
    if not is_safe_privacy:
        logger.error("Privacy leak detected in assistant output: %s. Blocking response.", privacy_reason)
        raw_answer = "I cannot answer that from the available data. The response was suppressed to prevent disclosure of confidential individual or small demographic group data."

    # 7. Generate Citations & Determine Status
    citations = build_citations(tools_called_models, raw_answer)
    status = "ok"
    if "cannot answer that" in raw_answer.lower() or "suppressed" in raw_answer.lower():
        status = "abstained"

    # 8. Audit Logging (Scrubbed Question, Tools Called, Never Full Unredacted Answer)
    try:
        from app.services.audit_service import log_audit_event
        await log_audit_event(
            action=ACTION_ASSISTANT_QUERY,
            db=db,
            tenant_id=caller.tenant_id,
            user_id=caller.user_id,
            resource="assistant/ask",
            details={
                "question_preview": clean_question[:120],
                "tools_called": [t.tool_name for t in tools_called_models],
                "status": status,
                "grounded": is_grounded,
            },
        )
    except Exception as audit_exc:
        logger.warning("Failed to record assistant audit log: %s", audit_exc)

    return AssistantAskResponse(
        answer=raw_answer,
        status=status,
        grounded=is_grounded,
        tools_called=tools_called_models,
        citations=citations,
        conversation_id=conversation_id,
    )
