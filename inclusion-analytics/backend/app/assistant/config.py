"""
Configuration for the Natural-Language Assistant module.
Reads settings from environment variables; provides deterministic defaults for testing.
"""
from __future__ import annotations

import os
from typing import Literal

AssistantProviderType = Literal["mock", "openai", "anthropic", "gemini"]

# Provider and Model settings
ASSISTANT_PROVIDER: AssistantProviderType = os.getenv("ASSISTANT_PROVIDER", "mock").lower().strip()  # type: ignore
ASSISTANT_API_KEY: str = os.getenv("ASSISTANT_API_KEY", "").strip()
ASSISTANT_MODEL: str = os.getenv("ASSISTANT_MODEL", "gpt-4o-mini" if ASSISTANT_PROVIDER == "openai" else "mock-v1").strip()
ASSISTANT_BASE_URL: str = os.getenv("ASSISTANT_BASE_URL", "").strip()

# Resilience & Timeouts
ASSISTANT_TIMEOUT_SECONDS: float = float(os.getenv("ASSISTANT_TIMEOUT_SECONDS", "12.0"))
ASSISTANT_MAX_RETRIES: int = int(os.getenv("ASSISTANT_MAX_RETRIES", "2"))
CIRCUIT_BREAKER_FAIL_THRESHOLD: int = int(os.getenv("CIRCUIT_BREAKER_FAIL_THRESHOLD", "3"))
CIRCUIT_BREAKER_RESET_TIMEOUT: float = float(os.getenv("CIRCUIT_BREAKER_RESET_TIMEOUT", "60.0"))

# Rate Limiting & Daily Caps
ASSISTANT_USER_RATE_LIMIT_PER_MINUTE: int = int(os.getenv("ASSISTANT_USER_RATE_LIMIT", "20"))
ASSISTANT_TENANT_DAILY_CAP: int = int(os.getenv("ASSISTANT_TENANT_DAILY_CAP", "200"))

# Safety & Scope Bounds
MAX_HISTORY_MESSAGES: int = 6
MAX_TOOL_CALLS_PER_QUERY: int = 4
MAX_GENERATED_TOKENS: int = 512
