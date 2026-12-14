"""
Natural-Language Assistant package.
Provides evidence-constrained, uncertainty-aware answers about platform metrics.
"""
from __future__ import annotations

from app.assistant.service import (
    ask_assistant,
    get_assistant_suggestions,
    is_assistant_enabled_for_tenant,
    check_rate_limits,
    AssistantDisabledError,
    AssistantRateLimitExceeded,
    ACTION_ASSISTANT_QUERY,
)
from app.assistant.tools import CallerContext, TOOL_SCHEMAS, execute_assistant_tool
from app.assistant.client import get_llm_client, MockLLMProvider, assistant_circuit_breaker
from app.assistant.prompts import ASSISTANT_SYSTEM_PROMPT, ASSISTANT_SYSTEM_PROMPT_VERSION

__all__ = [
    "ask_assistant",
    "get_assistant_suggestions",
    "is_assistant_enabled_for_tenant",
    "check_rate_limits",
    "AssistantDisabledError",
    "AssistantRateLimitExceeded",
    "CallerContext",
    "TOOL_SCHEMAS",
    "execute_assistant_tool",
    "get_llm_client",
    "MockLLMProvider",
    "assistant_circuit_breaker",
    "ASSISTANT_SYSTEM_PROMPT",
    "ASSISTANT_SYSTEM_PROMPT_VERSION",
    "ACTION_ASSISTANT_QUERY",
]
