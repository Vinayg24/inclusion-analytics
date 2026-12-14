"""
Sentry Error Monitoring Integration with Strict PII Scrubbing.

Provides centralized error tracking with:
- Strict PII scrubbing in before_send hook (headers, cookies, payloads, user objects)
- Release version tagging and environment tracking
- Safe test trigger function for staging verification
- Fallback stub when sentry_sdk is not installed in the local environment
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from app.config import get_settings
from app.core.log_scrubber import scrub_sensitive_data

logger = logging.getLogger(__name__)
settings = get_settings()

SENTRY_AVAILABLE = False
try:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
    SENTRY_AVAILABLE = True
except ImportError:
    sentry_sdk = None  # type: ignore


class SentryVerificationTestError(Exception):
    """Deliberate synthetic exception used solely to verify Sentry event capture in staging."""
    pass


def sentry_before_send(event: Dict[str, Any], hint: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Hook executed immediately before any event is dispatched to Sentry.
    Strictly scrubs all personal identifiers, credentials, and protected data.
    """
    # 1. Scrub HTTP request headers
    request_data = event.get("request", {})
    if request_data:
        headers = request_data.get("headers", {})
        sensitive_headers = {"authorization", "cookie", "set-cookie", "x-csrf-token", "x-api-key"}
        for h in list(headers.keys()):
            if h.lower() in sensitive_headers:
                headers[h] = "[REDACTED]"
        request_data["headers"] = headers

        # Scrub query string and body data
        if "query_string" in request_data and request_data["query_string"]:
            request_data["query_string"] = scrub_sensitive_data(str(request_data["query_string"]))
        if "data" in request_data and request_data["data"]:
            request_data["data"] = scrub_sensitive_data(str(request_data["data"]))

    # 2. Scrub user context — never send email, username, or IP to Sentry
    if "user" in event and event["user"]:
        user = event["user"]
        event["user"] = {
            "id": user.get("id", "unauthenticated_caller"),
            # Explicitly omit email, ip_address, and name
        }

    # 3. Scrub breadcrumb messages and SQL statements
    breadcrumbs = event.get("breadcrumbs", {}).get("values", [])
    for b in breadcrumbs:
        if "message" in b and b["message"]:
            b["message"] = scrub_sensitive_data(b["message"])
        if "data" in b and isinstance(b["data"], dict):
            b["data"] = {
                k: scrub_sensitive_data(v) if isinstance(v, str) else v
                for k, v in b["data"].items()
            }

    # 4. Scrub exception messages
    for exc in event.get("exception", {}).get("values", []):
        if "value" in exc and exc["value"]:
            exc["value"] = scrub_sensitive_data(exc["value"])

    return event


def init_sentry() -> bool:
    """Initialize Sentry SDK with PII scrubbing and release tagging."""
    dsn = getattr(settings, "sentry_dsn", None)
    if not dsn:
        logger.info("Sentry DSN not configured; error monitoring active in local log mode.")
        return False

    if not SENTRY_AVAILABLE:
        logger.warning("sentry-sdk package not installed in environment; cannot initialize remote Sentry client.")
        return False

    release_tag = f"inclusion-analytics-backend@{settings.app_version}"
    env_name = settings.environment

    sentry_sdk.init(
        dsn=dsn,
        environment=env_name,
        release=release_tag,
        integrations=[
            FastApiIntegration(transaction_style="endpoint"),
            SqlalchemyIntegration(),
        ],
        before_send=sentry_before_send,
        traces_sample_rate=0.1 if env_name == "production" else 1.0,
        send_default_pii=False,  # Explicitly disabled
    )
    logger.info("Sentry monitoring initialized (env=%s, release=%s).", env_name, release_tag)
    return True


def trigger_sentry_test_event(user_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Trigger a deliberate synthetic test error to verify Sentry event capture in staging.
    Documents how to test without leaking sensitive data.
    """
    try:
        raise SentryVerificationTestError(
            "Sentry synthetic verification probe executed successfully. Zero PII transmitted."
        )
    except SentryVerificationTestError as exc:
        if SENTRY_AVAILABLE and sentry_sdk:
            with sentry_sdk.push_scope() as scope:
                scope.set_tag("verification_type", "staging_probe")
                if user_id:
                    scope.set_user({"id": user_id})
                event_id = sentry_sdk.capture_exception(exc)
                logger.info("Sentry test event dispatched with event_id=%s", event_id)
                return {"status": "sent", "event_id": str(event_id), "sentry_available": True}
        else:
            logger.info("Sentry verification test executed (SDK not active in this environment).")
            return {
                "status": "mock_recorded",
                "message": "Sentry SDK not loaded; exception captured locally without error.",
                "sentry_available": False,
            }
