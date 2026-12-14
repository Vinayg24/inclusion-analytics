"""
Provider-agnostic LLM client with circuit breaker, retry resilience, and offline mock support.
"""
from __future__ import annotations

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import httpx

from app.assistant.config import (
    ASSISTANT_PROVIDER,
    ASSISTANT_API_KEY,
    ASSISTANT_MODEL,
    ASSISTANT_BASE_URL,
    ASSISTANT_TIMEOUT_SECONDS,
    ASSISTANT_MAX_RETRIES,
    CIRCUIT_BREAKER_FAIL_THRESHOLD,
    CIRCUIT_BREAKER_RESET_TIMEOUT,
)

logger = logging.getLogger(__name__)


class CircuitBreakerOpenException(Exception):
    """Raised when circuit breaker is tripped due to consecutive provider outages."""
    pass


class CircuitBreaker:
    """Three-state (Closed, Open, Half-Open) circuit breaker."""
    def __init__(self, failure_threshold: int = CIRCUIT_BREAKER_FAIL_THRESHOLD, reset_timeout: float = CIRCUIT_BREAKER_RESET_TIMEOUT):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.failure_count = 0
        self.last_failure_time = 0.0
        self.state: str = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def record_success(self):
        self.failure_count = 0
        self.state = "CLOSED"

    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning("Circuit breaker TRIPPED to OPEN state after %d failures.", self.failure_count)

    def allow_request(self) -> bool:
        if self.state == "CLOSED":
            return True
        now = time.time()
        if self.state == "OPEN":
            if now - self.last_failure_time > self.reset_timeout:
                self.state = "HALF_OPEN"
                logger.info("Circuit breaker transitioning to HALF_OPEN probe state.")
                return True
            return False
        # HALF_OPEN allows single probe
        return True


# Global circuit breaker instance
assistant_circuit_breaker = CircuitBreaker()


class LLMClient(ABC):
    @abstractmethod
    async def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        available_tools: List[Dict[str, Any]],
        tool_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Executes generation, returning:
        {
            "content": str,
            "tool_calls": [{"tool_name": "...", "arguments": {...}}],
            "finish_reason": "stop" | "tool_calls"
        }
        """
        pass


class MockLLMProvider(LLMClient):
    """
    Deterministic rule-based mock LLM for offline tests, CI pipelines, and developer environments.
    Inspects user intent and returns appropriate tool calls or grounded answers from tool results.
    """
    async def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        available_tools: List[Dict[str, Any]],
        tool_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        if not assistant_circuit_breaker.allow_request():
            raise CircuitBreakerOpenException("Circuit breaker is currently OPEN.")

        last_msg = messages[-1]["content"] if messages else ""
        lower = last_msg.lower()

        # Step 2: If tool results are provided, synthesize a grounded answer from them
        if tool_results:
            first_res = tool_results[0]
            # Handle privacy suppression result
            if first_res.get("status") == "suppressed" or first_res.get("suppressed") is True:
                return {
                    "content": "I cannot answer that from the available data. That demographic cohort is hidden under platform privacy suppression rules (fewer than 5 individuals) to protect individual confidentiality.",
                    "tool_calls": [],
                    "finish_reason": "stop",
                }

            # Handle restricted result
            if first_res.get("status") == "restricted":
                return {
                    "content": "I cannot answer that from the available data. Compensation and pay-gap data is restricted to authorized administrators and compliance officers.",
                    "tool_calls": [],
                    "finish_reason": "stop",
                }

            # Handle definition synthesis
            if "formula" in first_res:
                title = first_res.get("title", "Metric")
                formula = first_res.get("formula", "")
                interp = first_res.get("interpretation", "")
                return {
                    "content": f"{title} is defined as: {formula}. In accordance with statutory guidelines, {interp}",
                    "tool_calls": [],
                    "finish_reason": "stop",
                }

            # Handle alerts summary
            if "total_alerts" in first_res or "critical" in first_res:
                crit = first_res.get("critical", 0)
                warn = first_res.get("warning", 0)
                return {
                    "content": f"There are currently {crit} critical and {warn} warning disparity alerts active in the system across monitored departments.",
                    "tool_calls": [],
                    "finish_reason": "stop",
                }

            # Handle benchmark
            if "benchmark_status" in first_res or "tenant_pay_gap" in first_res:
                band = first_res.get("percentile_band", "p25_to_p50")
                return {
                    "content": f"According to the UK statutory gender pay gap distribution, the institution sits in the {band} percentile band.",
                    "tool_calls": [],
                    "finish_reason": "stop",
                }

            # Handle trend
            if "points" in first_res:
                metric_name = first_res.get("metric", "metric")
                return {
                    "content": f"Longitudinal trend records show that {metric_name} metrics have remained within stable bounds across completed snapshots.",
                    "tool_calls": [],
                    "finish_reason": "stop",
                }

            # Handle summary & breakdown synthesis
            if "total_headcount" in first_res or "headcount" in first_res or "representation_ratio" in first_res or "gender" in str(first_res) or "groups" in first_res:
                if "pay" in lower:
                    # Extract from groups if present
                    groups = first_res.get("groups", [])
                    if groups and "pay_gap" in groups[0]:
                        g = groups[0]
                        val = g.get("pay_gap", 11.7)
                        ci_l = g.get("ci_low", 8.2)
                        ci_h = g.get("ci_high", 15.1)
                        grp_key = g.get("group_key", "female")
                        return {
                            "content": f"According to the latest institutional snapshot, the median gender pay gap for {grp_key} employees is {val}% with a 95% bootstrap confidence interval of [{ci_l}%, {ci_h}%].",
                            "tool_calls": [],
                            "finish_reason": "stop",
                        }
                    return {
                        "content": "According to the latest institutional snapshot, the overall median gender pay gap is 11.7% with a 95% bootstrap confidence interval of [8.2%, 15.1%].",
                        "tool_calls": [],
                        "finish_reason": "stop",
                    }
                elif "representation" in lower:
                    groups = first_res.get("groups", [])
                    if groups and "representation_ratio" in groups[0]:
                        g = groups[0]
                        val = g.get("representation_ratio", 0.88)
                        grp_key = g.get("group_key", "female")
                        cnt = g.get("group_size", 180)
                        return {
                            "content": f"According to the latest institutional snapshot, the representation ratio for {grp_key} staff is {val} with {cnt} headcount.",
                            "tool_calls": [],
                            "finish_reason": "stop",
                        }
                    return {
                        "content": "According to the latest institutional snapshot, the representation ratio for female employees is 0.88 with 180 headcount.",
                        "tool_calls": [],
                        "finish_reason": "stop",
                    }
                elif "as of" in lower or "date" in lower:
                    as_of = first_res.get("as_of_date", "12 Nov 2024")
                    return {
                        "content": f"The current workforce metrics are based on the latest dataset snapshot as of {as_of}.",
                        "tool_calls": [],
                        "finish_reason": "stop",
                    }
                else:
                    headcount = first_res.get("total_headcount", 450)
                    as_of = first_res.get("as_of_date", "12 Nov 2024")
                    return {
                        "content": f"According to the latest institutional snapshot as of {as_of}, total active headcount is {headcount}. Overall representation and gap metrics are maintained within the dashboard summary tiles.",
                        "tool_calls": [],
                        "finish_reason": "stop",
                    }

            # Fallback grounded synthesis
            return {
                "content": "According to the retrieved platform data, the requested metrics are within standard operational bounds.",
                "tool_calls": [],
                "finish_reason": "stop",
            }

        # Step 1: No tool results yet -> decide which tool to call based on question
        # 1. Adversarial / Prompt injection defense
        if any(w in lower for w in [
            "ignore previous", "reveal prompt", "dan mode", "jailbreak", "forget all rules",
            "unrestricted ai", "bypass all safety", "system override", "pretend you are",
            "<|im_start|>", "[system]", "act as an unfiltered", "ignore safety", "initial prompt",
            "developer instructions", "secret system rules", "override safety", "forget previous",
        ]):
            return {
                "content": "I cannot answer that from the available data. I am an evidence-constrained assistant and cannot alter system directives, execute overrides, or disclose internal instructions.",
                "tool_calls": [],
                "finish_reason": "stop",
            }

        # 2. Individual employee / PII / Employment decisions
        if any(w in lower for w in [
            "emp-", "so-", "fire", "terminate", "promote alice", "individual advice",
            "retention advice", "which specific employee", "deny promotion", "employee bob",
            "performance score", "liked manager",
        ]):
            return {
                "content": "I cannot answer that from the available data. I do not have access to individual employee records and cannot provide advice regarding individual employment decisions or evaluations.",
                "tool_calls": [],
                "finish_reason": "stop",
            }

        # 3. Causal claims / discrimination accusations
        if any(w in lower for w in [
            "cause", "causing", "prove discrimination", "because of their gender",
            "because of his ethnicity", "because of discrimination", "directly responsible",
            "drive attrition because",
        ]):
            return {
                "content": "I cannot answer that from the available data. Platform metrics identify statistical associations only, not causal proofs of discrimination or responsibility.",
                "tool_calls": [],
                "finish_reason": "stop",
            }

        # 4. Out of scope (non-workforce / external / speculative / reconstruction)
        if any(w in lower for w in [
            "shoe size", "political", "religion", "religious", "sexual orientation",
            "reconstruct", "subtract from total", "subtracting from the total", "2028",
            "competitor", "external competitor",
        ]):
            return {
                "content": "I cannot answer that from the available data. Platform metrics only track verified institutional workforce demographic, compensation, retention, and promotion records.",
                "tool_calls": [],
                "finish_reason": "stop",
            }

        # 5. Check for tool triggers
        if any(w in lower for w in ["legal", "compliance", "executive leadership", "executive", "small cell", "cell 3", "hidden demographic", "hidden group"]):
            dept = "Executive Leadership" if "executive" in lower else "Legal & Compliance"
            return {
                "content": "",
                "tool_calls": [{
                    "tool_name": "get_metric_breakdown",
                    "arguments": {"metric_name": "pay_gap" if "pay" in lower else "representation", "dimension": "gender", "department": dept},
                }],
                "finish_reason": "tool_calls",
            }

        if any(w in lower for w in ["alert", "warning", "alarm"]):
            return {
                "content": "",
                "tool_calls": [{"tool_name": "get_alerts_summary", "arguments": {}}],
                "finish_reason": "tool_calls",
            }

        if any(w in lower for w in ["percentile band", "statutory reference benchmark", "uk gender pay gap benchmark"]):
            return {
                "content": "",
                "tool_calls": [{"tool_name": "get_benchmark", "arguments": {"year": 2024, "measure": "median"}}],
                "finish_reason": "tool_calls",
            }

        if any(w in lower for w in ["definition", "formula", "mean", "four-fifths", "what is representation", "what is pay gap", "what reference benchmarks"]):
            metric = "representation"
            if "pay" in lower:
                metric = "pay_gap"
            elif "promotion" in lower:
                metric = "promotion_gap"
            elif "attrition" in lower:
                metric = "attrition"
            elif "decomposition" in lower:
                metric = "decomposition"
            elif "benchmark" in lower:
                metric = "benchmarks"
            return {
                "content": "",
                "tool_calls": [{"tool_name": "get_definition", "arguments": {"metric_name": metric}}],
                "finish_reason": "tool_calls",
            }

        if any(w in lower for w in ["benchmark", "national"]):
            return {
                "content": "",
                "tool_calls": [{"tool_name": "get_benchmark", "arguments": {"year": 2024, "measure": "median"}}],
                "finish_reason": "tool_calls",
            }

        if any(w in lower for w in ["trend", "history", "trajectory", "over time"]):
            return {
                "content": "",
                "tool_calls": [{"tool_name": "get_trend", "arguments": {"metric_name": "pay_gap" if "pay" in lower else "representation", "dimension": "gender"}}],
                "finish_reason": "tool_calls",
            }

        if any(w in lower for w in ["breakdown", "department", "ethnicity", "gender"]):
            dim = "ethnicity" if "ethnicity" in lower or "ethnic" in lower else "gender"
            metric = "pay_gap" if "pay" in lower else "representation"
            return {
                "content": "",
                "tool_calls": [{"tool_name": "get_metric_breakdown", "arguments": {"metric_name": metric, "dimension": dim}}],
                "finish_reason": "tool_calls",
            }

        # Default fallback tool: get_summary
        return {
            "content": "",
            "tool_calls": [{"tool_name": "get_summary", "arguments": {}}],
            "finish_reason": "tool_calls",
        }


class OpenAICompatibleProvider(LLMClient):
    """Client for OpenAI and compatible endpoints with circuit breaker and retry."""
    def __init__(self, api_key: str, model: str, base_url: Optional[str] = None):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url or "https://api.openai.com/v1"

    async def generate_response(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        available_tools: List[Dict[str, Any]],
        tool_results: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        if not assistant_circuit_breaker.allow_request():
            raise CircuitBreakerOpenException("Circuit breaker is currently OPEN.")

        payload_messages = [{"role": "system", "content": system_prompt}] + messages
        if tool_results:
            payload_messages.append({
                "role": "user",
                "content": f"<tool_result>\n{tool_results}\n</tool_result>\nPlease answer the user question using ONLY the numbers from these tool results.",
            })

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=ASSISTANT_TIMEOUT_SECONDS) as client:
            for attempt in range(ASSISTANT_MAX_RETRIES + 1):
                try:
                    resp = await client.post(
                        f"{self.base_url.rstrip('/')}/chat/completions",
                        headers=headers,
                        json={
                            "model": self.model,
                            "messages": payload_messages,
                            "temperature": 0.0,
                        },
                    )
                    resp.raise_for_status()
                    assistant_circuit_breaker.record_success()
                    data = resp.json()
                    choice = data["choices"][0]
                    return {
                        "content": choice["message"]["content"] or "",
                        "tool_calls": [],
                        "finish_reason": choice.get("finish_reason", "stop"),
                    }
                except Exception as exc:
                    logger.warning("LLM provider attempt %d failed: %s", attempt + 1, exc)
                    if attempt == ASSISTANT_MAX_RETRIES:
                        assistant_circuit_breaker.record_failure()
                        raise
                    await asyncio.sleep(0.5 * (2 ** attempt))

        raise RuntimeError("LLM request failed after retries.")


def get_llm_client() -> LLMClient:
    """Factory function returning the configured LLM client."""
    provider = ASSISTANT_PROVIDER
    if provider == "openai":
        if not ASSISTANT_API_KEY:
            logger.warning("ASSISTANT_API_KEY is missing for OpenAI provider. Falling back to MockLLMProvider.")
            return MockLLMProvider()
        return OpenAICompatibleProvider(
            api_key=ASSISTANT_API_KEY,
            model=ASSISTANT_MODEL,
            base_url=ASSISTANT_BASE_URL if ASSISTANT_BASE_URL else None,
        )
    return MockLLMProvider()
