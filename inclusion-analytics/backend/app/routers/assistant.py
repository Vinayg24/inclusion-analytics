"""
Natural-Language Assistant API endpoints.
Provides POST /assistant/ask and GET /assistant/suggestions with caller-level RBAC and tenant isolation.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.models.user import User
from app.schemas.assistant import (
    AssistantAskRequest,
    AssistantAskResponse,
    AssistantSuggestionsResponse,
)
from app.assistant import (
    ask_assistant,
    get_assistant_suggestions,
    CallerContext,
    AssistantDisabledError,
    AssistantRateLimitExceeded,
)

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/assistant", tags=["assistant"])


def _can_user_access_pay_gap(user: User) -> bool:
    """Evaluate whether the user is authorized to inspect pay-gap metrics."""
    if user.role_obj and user.role_obj.name == "admin":
        return True
    if settings.viewer_can_see_pay_gap:
        return True
    permissions = user.role_obj.permissions if user.role_obj else {}
    return bool(permissions.get("can_view_pay_gap", False))


@router.post(
    "/ask",
    response_model=AssistantAskResponse,
    summary="Query platform metrics via evidence-constrained natural language assistant",
)
async def ask_assistant_endpoint(
    request: AssistantAskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AssistantAskResponse:
    """
    Submits a natural-language question. The assistant evaluates queries using read-only tools
    scoped to the authenticated caller's tenant and role. All generated numerical facts are validated
    against tool outputs prior to return.
    """
    can_view_pay = _can_user_access_pay_gap(current_user)
    role_name = current_user.role_obj.name if current_user.role_obj else "viewer"

    caller = CallerContext(
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        role_name=role_name,
        can_view_pay_gap=can_view_pay,
    )

    try:
        response = await ask_assistant(request, caller, db)
        return response
    except AssistantDisabledError as disabled_err:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The natural-language assistant is currently disabled for this tenant.",
        ) from disabled_err
    except AssistantRateLimitExceeded as rate_err:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(rate_err),
        ) from rate_err
    except Exception as exc:
        logger.error("Unhandled assistant endpoint exception: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal assistant processing error.",
        ) from exc


@router.get(
    "/suggestions",
    response_model=AssistantSuggestionsResponse,
    summary="Retrieve dynamically generated suggested questions based on available metrics",
)
async def get_assistant_suggestions_endpoint(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AssistantSuggestionsResponse:
    """Returns 3-5 relevant suggested questions for the caller's active dataset."""
    return await get_assistant_suggestions(current_user.tenant_id, db)
