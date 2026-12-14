"""
Structured logging configuration with Request ID propagation and PII scrubbing.

Outputs logs in structured JSON format in production/staging and clean
formatted logs in development/test.
"""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from app.config import get_settings
from app.core.log_scrubber import SensitiveDataScrubberFilter, scrub_sensitive_data
from app.middleware.request_id import current_request_id, current_tenant_id, current_user_id


class JSONLogFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        msg = scrub_sensitive_data(record.getMessage())
        rid = getattr(record, "request_id", None) or current_request_id.get()
        tid = getattr(record, "tenant_id", None) or current_tenant_id.get()
        uid = getattr(record, "user_id", None) or current_user_id.get()

        log_payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": msg,
        }
        if rid:
            log_payload["request_id"] = str(rid)
        if tid:
            log_payload["tenant_id"] = str(tid)
        if uid:
            log_payload["user_id"] = str(uid)

        if record.exc_info:
            log_payload["exception"] = scrub_sensitive_data(self.formatException(record.exc_info))

        return json.dumps(log_payload)


class DevelopmentLogFormatter(logging.Formatter):
    """Clean terminal log formatter with request_id prefix for local development."""

    def format(self, record: logging.LogRecord) -> str:
        rid = getattr(record, "request_id", None) or current_request_id.get()
        rid_prefix = f" [{rid[:12]}]" if rid else ""
        record.msg = scrub_sensitive_data(str(record.msg))
        base_formatted = super().format(record)
        if rid_prefix and not base_formatted.startswith(f"[{record.levelname}"):
            return f"{base_formatted}{rid_prefix}"
        return base_formatted


def setup_logging() -> None:
    """Initialize root and application loggers based on environment."""
    settings = get_settings()
    log_level = logging.DEBUG if settings.debug else logging.INFO

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Attach PII scrubber filter to root logger
    scrubber_filter = SensitiveDataScrubberFilter()
    root_logger.addFilter(scrubber_filter)

    # Remove existing handlers to avoid duplicates on reloads
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    if settings.environment in ("production", "staging"):
        handler.setFormatter(JSONLogFormatter())
    else:
        handler.setFormatter(
            DevelopmentLogFormatter(
                "[%(asctime)s] %(levelname)-7s [%(name)s] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
    root_logger.addHandler(handler)

    # Silence overly verbose third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("aiosqlite").setLevel(logging.WARNING)
