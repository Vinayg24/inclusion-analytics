"""
FastAPI router for the Alert Engine.
Enforces multi-tenant scoping, strict RBAC, privacy suppression, and immutable audit logging.
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.middleware.rbac import require_admin
from app.models.alert import Alert, AlertEvent, AlertThreshold
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.alert import (
    AlertActionRequest,
    AlertEventRead,
    AlertListResponse,
    AlertPreviewResponse,
    AlertRead,
    AlertRunRequest,
    AlertRunResponse,
    AlertSummaryResponse,
    AlertThresholdItem,
    AlertThresholdsResponse,
    AlertThresholdsUpdateRequest,
)
from app.services.alert_service import (
    RULE_EXPLANATIONS,
    ensure_default_thresholds,
    generate_alerts,
    preview_alerts_dry_run,
)
from app.services.audit_service import log_audit_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/alerts", tags=["alerts"])

# Audit Action Constants
ACTION_ALERTS_LIST = "ALERTS_LIST_VIEWED"
ACTION_ALERT_DETAIL = "ALERT_DETAIL_VIEWED"
ACTION_ALERT_ACKNOWLEDGED = "ALERT_ACKNOWLEDGED"
ACTION_ALERT_RESOLVED = "ALERT_RESOLVED"
ACTION_ALERT_THRESHOLDS_VIEWED = "ALERT_THRESHOLDS_VIEWED"
ACTION_ALERT_THRESHOLDS_UPDATED = "ALERT_THRESHOLDS_UPDATED"
ACTION_ALERTS_SUMMARY = "ALERTS_SUMMARY_VIEWED"
ACTION_ALERTS_EVALUATION_RUN = "ALERTS_EVALUATION_RUN"


def _can_user_access_pay_gap(user: User) -> bool:
    """Evaluate whether user has permission to view pay-gap related alerts."""
    if user.role_obj and user.role_obj.name == "admin":
        return True
    settings = get_settings()
    if settings.viewer_can_see_pay_gap:
        return True
    permissions = user.role_obj.permissions if user.role_obj else {}
    return bool(permissions.get("can_view_pay_gap", False))


def _compute_drill_down_href(alert: Alert) -> str:
    """Compute dashboard drill-down deep link based on alert type and scope."""
    dept = alert.scope.get("department", "")
    dim = alert.scope.get("dimension", "")
    if alert.type == "promotion_gap":
        return f"/dashboard/promotion-gap?department={dept}&dimension={dim}"
    elif alert.type == "pay_gap":
        return f"/dashboard/pay-gap?department={dept}&dimension={dim}"
    elif alert.type == "representation_low":
        return f"/dashboard/representation?department={dept}&dimension={dim}"
    elif alert.type in ("attrition_concentration", "attrition_spike"):
        return f"/dashboard/attrition?department={dept}"
    elif alert.type == "fairness_drift":
        return "/ml/model-info"
    elif alert.type == "data_quality":
        return "/upload"
    return "/dashboard"


# =============================================================================
# ENDPOINTS
# =============================================================================

@router.get(
    "",
    response_model=AlertListResponse,
    summary="List tenant alerts with filtering, sorting, and pagination",
)
async def list_alerts_endpoint(
    status_filter: Optional[str] = Query(None, alias="status", description="open, acknowledged, resolved"),
    severity: Optional[str] = Query(None, description="action, watch, info"),
    alert_type: Optional[str] = Query(None, alias="type", description="Alert rule type"),
    department: Optional[str] = Query(None, description="Department name"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_at", description="created_at, severity, value, last_seen_at"),
    sort_order: str = Query("desc", description="asc or desc"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AlertListResponse:
    """
    Returns tenant-scoped alerts with optional filters.
    Masks pay-gap alerts for viewers without salary access permissions.
    """
    can_view_pay = _can_user_access_pay_gap(current_user)

    stmt = select(Alert).where(Alert.tenant_id == current_user.tenant_id)

    # Privacy / RBAC masking for pay gap
    if not can_view_pay:
        stmt = stmt.where(Alert.type != "pay_gap")

    if status_filter:
        stmt = stmt.where(Alert.status == status_filter)
    if severity:
        stmt = stmt.where(Alert.severity == severity)
    if alert_type:
        stmt = stmt.where(Alert.type == alert_type)
    if department:
        stmt = stmt.where(Alert.scope["department"].as_string() == department)

    # Total count
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    # Sorting
    sort_col = getattr(Alert, sort_by, Alert.created_at)
    if sort_order.lower() == "asc":
        stmt = stmt.order_by(sort_col.asc())
    else:
        stmt = stmt.order_by(sort_col.desc())

    # Pagination
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    rows = (await db.execute(stmt)).scalars().all()

    items = []
    for a in rows:
        ar = AlertRead.model_validate(a)
        ar.drill_down_href = _compute_drill_down_href(a)
        ar.rule_explanation = RULE_EXPLANATIONS.get(a.type, "")
        items.append(ar)

    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 1

    await log_audit_event(
        action=ACTION_ALERTS_LIST,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource="alerts",
    )

    return AlertListResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        items=items,
        suppressed_groups_note="Some alerts may be omitted to protect individual privacy (< 5 people).",
    )


@router.get(
    "/summary",
    response_model=AlertSummaryResponse,
    summary="Summary counts by severity and status for navigation badges",
)
async def get_alerts_summary_endpoint(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AlertSummaryResponse:
    """
    Returns counts by severity (action, watch, info) and status for the navigation badge.
    """
    can_view_pay = _can_user_access_pay_gap(current_user)

    stmt = select(Alert).where(Alert.tenant_id == current_user.tenant_id)
    if not can_view_pay:
        stmt = stmt.where(Alert.type != "pay_gap")

    all_alerts = (await db.execute(stmt)).scalars().all()

    by_severity = {"action": 0, "watch": 0, "info": 0}
    by_status = {"open": 0, "acknowledged": 0, "resolved": 0}
    total_open = 0

    for a in all_alerts:
        if a.status in by_status:
            by_status[a.status] += 1
        if a.status in ("open", "acknowledged"):
            total_open += 1
            if a.severity in by_severity:
                by_severity[a.severity] += 1

    await log_audit_event(
        action=ACTION_ALERTS_SUMMARY,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource="alerts/summary",
    )

    return AlertSummaryResponse(
        total_open=total_open,
        by_severity=by_severity,
        by_status=by_status,
        suppressed_groups_note="Some alerts are suppressed to protect individual privacy (< 5 individuals per cell).",
    )


@router.get(
    "/thresholds",
    response_model=AlertThresholdsResponse,
    summary="Get configurable alert thresholds (Admin only)",
)
async def get_thresholds_endpoint(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AlertThresholdsResponse:
    """
    Returns configured thresholds for the caller's tenant.
    """
    thresholds_map = await ensure_default_thresholds(current_user.tenant_id, db)

    items = [
        AlertThresholdItem.model_validate(t)
        for t in sorted(thresholds_map.values(), key=lambda x: x.alert_type)
    ]

    await log_audit_event(
        action=ACTION_ALERT_THRESHOLDS_VIEWED,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource="alerts/thresholds",
    )

    return AlertThresholdsResponse(
        tenant_id=current_user.tenant_id,
        thresholds=items,
    )


@router.put(
    "/thresholds",
    response_model=AlertThresholdsResponse,
    summary="Update alert thresholds with validation and audit logging (Admin only)",
)
async def update_thresholds_endpoint(
    payload: AlertThresholdsUpdateRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AlertThresholdsResponse:
    """
    Updates tenant alert thresholds, validating ranges and recording an audit trail.
    """
    thresholds_map = await ensure_default_thresholds(current_user.tenant_id, db)
    audit_changes: Dict[str, Any] = {}

    for item in payload.thresholds:
        existing = thresholds_map.get(item.alert_type)
        if existing:
            old_val = {"threshold": existing.threshold, "severity": existing.severity, "enabled": existing.enabled}
            existing.threshold = item.threshold
            if item.severity:
                existing.severity = item.severity
            if item.enabled is not None:
                existing.enabled = item.enabled
            existing.updated_by = current_user.email
            new_val = {"threshold": existing.threshold, "severity": existing.severity, "enabled": existing.enabled}
            audit_changes[item.alert_type] = {"old": old_val, "new": new_val}

    await db.commit()

    await log_audit_event(
        action=ACTION_ALERT_THRESHOLDS_UPDATED,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"alerts/thresholds?changes={len(audit_changes)}",
    )

    # Re-query refreshed thresholds
    refreshed_stmt = (
        select(AlertThreshold)
        .where(AlertThreshold.tenant_id == current_user.tenant_id)
        .order_by(AlertThreshold.alert_type)
    )
    refreshed_res = await db.execute(refreshed_stmt)
    items = [
        AlertThresholdItem.model_validate(t)
        for t in refreshed_res.scalars().all()
    ]
    return AlertThresholdsResponse(
        tenant_id=current_user.tenant_id,
        thresholds=items,
    )


@router.post(
    "/run",
    response_model=AlertRunResponse,
    summary="Manually trigger alert evaluation on dataset (Admin only)",
)
async def run_alerts_endpoint(
    payload: Optional[AlertRunRequest] = None,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AlertRunResponse:
    """
    Manually triggers alert evaluation for the tenant.
    Uses latest completed dataset if dataset_id is not specified.
    """
    dataset_id = payload.dataset_id if payload else None

    if not dataset_id:
        ds_stmt = (
            select(Dataset)
            .where(
                Dataset.tenant_id == current_user.tenant_id,
                Dataset.status.in_(["completed", "ready"]),
            )
            .order_by(Dataset.uploaded_at.desc())
            .limit(1)
        )
        latest_ds = (await db.execute(ds_stmt)).scalar_one_or_none()
        if not latest_ds:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No completed dataset available to evaluate alerts for this tenant.",
            )
        dataset_id = latest_ds.id

    result = await generate_alerts(
        tenant_id=current_user.tenant_id,
        dataset_id=dataset_id,
        db=db,
        user_id=current_user.id,
    )

    await log_audit_event(
        action=ACTION_ALERTS_EVALUATION_RUN,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"alerts/run?dataset_id={dataset_id}",
    )

    return AlertRunResponse(**result)


@router.get(
    "/preview",
    response_model=AlertPreviewResponse,
    summary="Preview alert triggering under hypothetical thresholds without persisting (Admin only)",
)
async def preview_alerts_endpoint(
    alert_type: Optional[str] = Query(None, description="Hypothetical alert type to test"),
    threshold: Optional[float] = Query(None, description="Hypothetical threshold value"),
    severity: Optional[str] = Query(None, description="Hypothetical severity level"),
    enabled: Optional[bool] = Query(None, description="Hypothetical enabled toggle"),
    dataset_id: Optional[uuid.UUID] = Query(None, description="Target dataset snapshot"),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AlertPreviewResponse:
    """
    Performs a read-only dry-run evaluation of alert rules for the tenant's active dataset.
    Permits real-time testing of threshold sensitivities in Admin settings.
    """
    overrides = None
    if alert_type and threshold is not None:
        overrides = {
            alert_type: {
                "threshold": threshold,
                "severity": severity or "watch",
                "enabled": enabled if enabled is not None else True,
            }
        }
    elif alert_type and enabled is not None:
        overrides = {
            alert_type: {
                "enabled": enabled,
            }
        }

    preview_res = await preview_alerts_dry_run(
        tenant_id=current_user.tenant_id,
        db=db,
        dataset_id=dataset_id,
        overrides=overrides,
    )
    return AlertPreviewResponse(**preview_res)


@router.get(
    "/{alert_id}",
    response_model=AlertRead,
    summary="Get alert detail, plain-language explanation, and lifecycle history",
)
async def get_alert_detail_endpoint(
    alert_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AlertRead:
    """
    Retrieves full detail of a specific alert, including its history of events.
    Enforces multi-tenant isolation and pay-gap access controls.
    """
    stmt = (
        select(Alert)
        .where(Alert.id == alert_id, Alert.tenant_id == current_user.tenant_id)
        .options(selectinload(Alert.events))
    )
    alert = (await db.execute(stmt)).scalar_one_or_none()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found",
        )

    # Pay gap RBAC check
    if alert.type == "pay_gap" and not _can_user_access_pay_gap(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view compensation disparity alerts.",
        )

    res = AlertRead.model_validate(alert)
    res.drill_down_href = _compute_drill_down_href(alert)
    res.rule_explanation = RULE_EXPLANATIONS.get(alert.type, "")
    res.events = [AlertEventRead.model_validate(e) for e in alert.events]

    await log_audit_event(
        action=ACTION_ALERT_DETAIL,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"alerts/{alert_id}",
    )

    return res


@router.post(
    "/{alert_id}/acknowledge",
    summary="Acknowledge an active alert (Admin only)",
)
async def acknowledge_alert_endpoint(
    alert_id: uuid.UUID,
    payload: Optional[AlertActionRequest] = None,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Acknowledges an alert, logging the administrative action in alert_events.
    """
    stmt = select(Alert).where(Alert.id == alert_id, Alert.tenant_id == current_user.tenant_id)
    alert = (await db.execute(stmt)).scalar_one_or_none()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found",
        )

    alert.status = "acknowledged"

    event = AlertEvent(
        id=uuid.uuid4(),
        alert_id=alert.id,
        actor_id=current_user.id,
        action="acknowledged",
        note=payload.note if payload else "Alert acknowledged by administrator.",
    )
    db.add(event)
    await db.commit()

    await log_audit_event(
        action=ACTION_ALERT_ACKNOWLEDGED,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"alerts/{alert_id}/acknowledge",
    )

    return {
        "status": "acknowledged",
        "alert_id": alert.id,
        "updated_at": event.created_at,
    }


@router.post(
    "/{alert_id}/resolve",
    summary="Resolve an active or acknowledged alert (Admin only)",
)
async def resolve_alert_endpoint(
    alert_id: uuid.UUID,
    payload: Optional[AlertActionRequest] = None,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Resolves an alert, recording the resolution rationale in alert_events.
    """
    stmt = select(Alert).where(Alert.id == alert_id, Alert.tenant_id == current_user.tenant_id)
    alert = (await db.execute(stmt)).scalar_one_or_none()

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alert {alert_id} not found",
        )

    alert.status = "resolved"

    event = AlertEvent(
        id=uuid.uuid4(),
        alert_id=alert.id,
        actor_id=current_user.id,
        action="resolved",
        note=payload.note if payload else "Alert resolved by administrator.",
    )
    db.add(event)
    await db.commit()

    await log_audit_event(
        action=ACTION_ALERT_RESOLVED,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"alerts/{alert_id}/resolve",
    )

    return {
        "status": "resolved",
        "alert_id": alert.id,
        "updated_at": event.created_at,
    }
