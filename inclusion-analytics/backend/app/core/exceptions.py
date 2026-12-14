"""
Global exception handling and standardized error responses.

Formats all API errors consistently as:
{
    "error": {
        "code": "<ERROR_CODE>",
        "message": "<Human readable description>",
        "details": <optional structured metadata>
    },
    "detail": <backward-compatible string or object>
}
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

HTTP_STATUS_CODE_MAP = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMIT_EXCEEDED",
    500: "INTERNAL_SERVER_ERROR",
    502: "BAD_GATEWAY",
    503: "SERVICE_UNAVAILABLE",
}


def build_error_response(
    status_code: int,
    message: str,
    code: str | None = None,
    details: Any = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Construct a uniform error response."""
    resolved_code = code or HTTP_STATUS_CODE_MAP.get(status_code, "ERROR")
    content = {
        "error": {
            "code": resolved_code,
            "message": message,
        },
        "detail": details if details is not None else message,
    }
    if details is not None:
        content["error"]["details"] = details

    return JSONResponse(
        status_code=status_code,
        content=content,
        headers=headers,
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handle Starlette and FastAPI HTTPExceptions."""
    details = None
    if isinstance(exc.detail, dict):
        message = exc.detail.get("message", "An error occurred.")
        details = exc.detail
    elif isinstance(exc.detail, list):
        message = "Validation or processing error."
        details = exc.detail
    else:
        message = str(exc.detail)

    return build_error_response(
        status_code=exc.status_code,
        message=message,
        details=details,
        headers=getattr(exc, "headers", None),
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle FastAPI / Pydantic request validation errors (422)."""
    raw_errors = exc.errors()
    simplified_errors = []
    for err in raw_errors:
        loc = " -> ".join(str(item) for item in err.get("loc", []))
        msg = err.get("msg", "Invalid value")
        simplified_errors.append({"field": loc, "message": msg})

    return build_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Request parameter validation failed.",
        code="VALIDATION_ERROR",
        details=simplified_errors,
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler for unexpected runtime exceptions (500)."""
    logger.exception("Unhandled server exception processing request %s %s: %s", request.method, request.url.path, exc)
    return build_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="An internal server error occurred.",
        code="INTERNAL_SERVER_ERROR",
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all centralized exception handlers on the FastAPI application."""
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    # Slowapi rate limit handler if installed
    try:
        from slowapi.errors import RateLimitExceeded

        async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
            return build_error_response(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                message=f"Rate limit exceeded: {exc.detail}",
                code="RATE_LIMIT_EXCEEDED",
            )

        app.add_exception_handler(RateLimitExceeded, rate_limit_handler)
    except ImportError:
        pass

