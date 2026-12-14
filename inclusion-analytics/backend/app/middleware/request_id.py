"""
Request ID and Distributed Correlation Middleware.

Extracts incoming X-Request-ID header or generates a cryptographically random
correlation ID. Sets it into contextvars for seamless propagation across
structured logging, service calls, and background tasks.
"""
from __future__ import annotations

import contextvars
import uuid
from typing import Callable, Optional

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

# Context variable for thread-safe / task-safe request ID access
current_request_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "current_request_id", default=None
)
current_tenant_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "current_tenant_id", default=None
)
current_user_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "current_user_id", default=None
)


def get_current_request_id() -> str:
    """Return the current correlation ID, or generate a standalone fallback."""
    rid = current_request_id.get()
    return rid or f"req_fallback_{uuid.uuid4().hex[:12]}"


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware ensuring every HTTP request carries a unique X-Request-ID.
    Propagates the ID to response headers and logging context.
    """

    HEADER_NAME = "X-Request-ID"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Extract existing X-Request-ID or generate new trace identifier
        req_id = request.headers.get(self.HEADER_NAME)
        if not req_id or len(req_id.strip()) == 0:
            req_id = f"req_{uuid.uuid4().hex[:16]}"
        else:
            req_id = req_id.strip()[:64]  # Sanitize length

        # Store in request state and contextvar
        request.state.request_id = req_id
        token_rid = current_request_id.set(req_id)

        try:
            response: Response = await call_next(request)
            response.headers[self.HEADER_NAME] = req_id
            return response
        finally:
            current_request_id.reset(token_rid)

