"""
Security middlewares for FastAPI:
- Security headers (CSP, HSTS, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, X-Frame-Options)
- Request body payload size limits (rejects 413 Entity Too Large)
- Request execution timeouts (prevents resource starvation / Slowloris)
"""
from __future__ import annotations

import asyncio
import logging
from typing import Callable

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Injects industry-standard HTTP security response headers."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response: Response = await call_next(request)

        # 1. Content Security Policy (allow Swagger UI CDN and eval on /docs and /redoc)
        path = request.url.path
        if path in ("/docs", "/redoc", "/openapi.json") or path.startswith(("/docs/", "/redoc/")):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://unpkg.com; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://unpkg.com; "
                "img-src 'self' data: https://fastapi.tiangolo.com https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://unpkg.com; "
                "font-src 'self' data: https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://unpkg.com; "
                "connect-src 'self' http://localhost:* http://127.0.0.1:* https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://unpkg.com https://fastapi.tiangolo.com; "
                "worker-src 'self' blob:; "
                "frame-ancestors 'none'; "
                "object-src 'none'; "
                "base-uri 'self';"
            )
        else:
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "frame-ancestors 'none'; "
                "object-src 'none'; "
                "base-uri 'self'; "
                "form-action 'self';"
            )

        # 2. Strict Transport Security (HSTS)
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )

        # 3. MIME sniffing protection
        response.headers["X-Content-Type-Options"] = "nosniff"

        # 4. Clickjacking protection (legacy X-Frame-Options alongside frame-ancestors)
        response.headers["X-Frame-Options"] = "DENY"

        # 5. Referrer Policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # 6. Permissions Policy
        response.headers["Permissions-Policy"] = (
            "geolocation=(), camera=(), microphone=(), payment=()"
        )

        # 7. Suppress server technology identification
        if "Server" in response.headers:
            del response.headers["Server"]

        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Enforces maximum allowed request payload size to block denial-of-service attempts."""

    def __init__(self, app, max_size_bytes: int = 15 * 1024 * 1024):
        super().__init__(app)
        self.max_size_bytes = max_size_bytes

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                length = int(content_length)
                if length > self.max_size_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={
                            "error": {
                                "code": "REQUEST_ENTITY_TOO_LARGE",
                                "message": (
                                    f"Request body size ({length / (1024*1024):.1f} MB) "
                                    f"exceeds maximum allowed limit of {self.max_size_bytes / (1024*1024):.0f} MB."
                                ),
                            },
                            "detail": "Payload too large",
                        },
                    )
            except ValueError:
                pass

        return await call_next(request)


class RequestTimeoutMiddleware(BaseHTTPMiddleware):
    """Applies a hard execution timeout ceiling to prevent hung request threads."""

    def __init__(self, app, timeout_seconds: float = 30.0):
        super().__init__(app)
        self.timeout_seconds = timeout_seconds

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await asyncio.wait_for(call_next(request), timeout=self.timeout_seconds)
        except asyncio.TimeoutError:
            logger.error("Request %s %s timed out after %.1fs", request.method, request.url.path, self.timeout_seconds)
            return JSONResponse(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                content={
                    "error": {
                        "code": "GATEWAY_TIMEOUT",
                        "message": f"Request processing timed out after {self.timeout_seconds:.0f} seconds.",
                    },
                    "detail": "Request execution timeout",
                },
            )

