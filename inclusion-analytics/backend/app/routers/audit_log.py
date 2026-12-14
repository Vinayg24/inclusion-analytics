"""
Audit Log router — query, search, unmask IP, and export governance audit logs.
Restricted to Admin role only; strictly tenant-isolated.
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
import logging
from typing import Any, AsyncGenerator, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, asc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.limiter import limiter
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.middleware.rbac import require_admin
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.audit_log import (
    AuditLogItemSchema,
    AuditLogListResponse,
    RevealIPResponse,
)
from app.services.audit_service import (
    ACTION_AUDIT_LOG_EXPORT,
    ACTION_AUDIT_LOG_IP_REVEAL,
    ACTION_AUDIT_LOG_VIEW,
    log_audit_event,
    mask_ip_address,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/audit-log", tags=["audit-log"])


def _sanitize_csv_value(value: Any) -> str:
    """Neutralize formula injection by prepending ' to dangerous start characters."""
    if value is None:
        return ""
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{text}"
    return text


@router.get(
    "",
    response_model=AuditLogListResponse,
    summary="Query and search immutable audit logs with server-side pagination",
)
async def list_audit_logs(
    request: Request,
    user: Optional[str] = Query(None, description="Filter by user email or user ID"),
    action: Optional[str] = Query(None, description="Filter by specific action identifier"),
    resource: Optional[str] = Query(None, description="Filter by resource substring"),
    outcome: Optional[str] = Query(None, description="Filter by outcome: success, denied, error"),
    start_date: Optional[datetime] = Query(None, description="Start date filter (ISO-8601)"),
    end_date: Optional[datetime] = Query(None, description="End date filter (ISO-8601)"),
    search: Optional[str] = Query(None, description="Full-text search in action or resource"),
    sort_by: str = Query("timestamp", description="Column to sort by: timestamp, action, resource, outcome"),
    sort_order: str = Query("desc", description="Sort direction: asc or desc"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AuditLogListResponse:
    """
    Returns paginated audit events for the caller's tenant.
    IP addresses are masked to /24 by default to protect privacy.
    Admin role only.
    """
    stmt = (
        select(AuditLog)
        .options(selectinload(AuditLog.user))
        .where(AuditLog.tenant_id == admin_user.tenant_id)
    )

    count_stmt = (
        select(func.count(AuditLog.id))
        .where(AuditLog.tenant_id == admin_user.tenant_id)
    )

    # 1. Apply Filters
    if action:
        stmt = stmt.where(AuditLog.action == action.strip().upper())
        count_stmt = count_stmt.where(AuditLog.action == action.strip().upper())

    if outcome and outcome.lower() in ("success", "denied", "error"):
        stmt = stmt.where(AuditLog.outcome == outcome.lower())
        count_stmt = count_stmt.where(AuditLog.outcome == outcome.lower())

    if resource:
        stmt = stmt.where(AuditLog.resource.ilike(f"%{resource.strip()}%"))
        count_stmt = count_stmt.where(AuditLog.resource.ilike(f"%{resource.strip()}%"))

    if start_date:
        stmt = stmt.where(AuditLog.timestamp >= start_date)
        count_stmt = count_stmt.where(AuditLog.timestamp >= start_date)

    if end_date:
        stmt = stmt.where(AuditLog.timestamp <= end_date)
        count_stmt = count_stmt.where(AuditLog.timestamp <= end_date)

    if user:
        # Join with user table to filter by email or match user_id directly
        try:
            user_uuid = uuid.UUID(user.strip())
            stmt = stmt.where(AuditLog.user_id == user_uuid)
            count_stmt = count_stmt.where(AuditLog.user_id == user_uuid)
        except ValueError:
            stmt = stmt.join(User, AuditLog.user_id == User.id, isouter=True).where(
                User.email.ilike(f"%{user.strip()}%")
            )
            count_stmt = count_stmt.join(User, AuditLog.user_id == User.id, isouter=True).where(
                User.email.ilike(f"%{user.strip()}%")
            )

    if search:
        search_filter = or_(
            AuditLog.action.ilike(f"%{search.strip()}%"),
            AuditLog.resource.ilike(f"%{search.strip()}%"),
        )
        stmt = stmt.where(search_filter)
        count_stmt = count_stmt.where(search_filter)

    # 2. Total count
    total = (await db.execute(count_stmt)).scalar() or 0

    # 3. Sorting
    sort_col = AuditLog.timestamp
    if sort_by == "action":
        sort_col = AuditLog.action
    elif sort_by == "resource":
        sort_col = AuditLog.resource
    elif sort_by == "outcome":
        sort_col = AuditLog.outcome

    if sort_order.lower() == "asc":
        stmt = stmt.order_by(asc(sort_col))
    else:
        stmt = stmt.order_by(desc(sort_col))

    # 4. Pagination
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)

    rows = (await db.execute(stmt)).scalars().all()

    items: list[AuditLogItemSchema] = []
    for row in rows:
        email = row.user.email if row.user else None
        items.append(
            AuditLogItemSchema(
                id=row.id,
                tenant_id=row.tenant_id,
                user_id=row.user_id,
                user_email=email,
                action=row.action,
                resource=row.resource,
                timestamp=row.timestamp,
                ip_address=mask_ip_address(row.ip_address),
                ip_masked=True,
                request_id=row.request_id,
                user_agent=row.user_agent,
                outcome=row.outcome if row.outcome in ("success", "denied", "error") else "success",
                details=row.details,
            )
        )

    # Log this audit log view event itself
    await log_audit_event(
        action=ACTION_AUDIT_LOG_VIEW,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource="audit-log",
        ip_address=request.client.host if request.client else None,
        request_id=request.headers.get("x-request-id"),
        user_agent=request.headers.get("user-agent"),
        outcome="success",
        details={"page": page, "page_size": page_size, "total_results": total},
    )
    await db.commit()

    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return AuditLogListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "/{log_id}/reveal-ip",
    response_model=RevealIPResponse,
    summary="Reveal unmasked IP address for a specific audit log record",
)
async def reveal_ip_address(
    log_id: uuid.UUID,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> RevealIPResponse:
    """
    Unmasks the full IP address of an audit log entry for security investigation.
    Strictly tenant-isolated. This action is itself immutably audit-logged.
    Admin role only.
    """
    stmt = select(AuditLog).where(
        AuditLog.id == log_id,
        AuditLog.tenant_id == admin_user.tenant_id,
    )
    entry = (await db.execute(stmt)).scalar_one_or_none()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit log entry not found or does not belong to your institution.",
        )

    revealed_at = datetime.now(timezone.utc)

    # Log the IP reveal action immutably
    await log_audit_event(
        action=ACTION_AUDIT_LOG_IP_REVEAL,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"audit-log/{log_id}/reveal-ip",
        ip_address=request.client.host if request.client else None,
        request_id=request.headers.get("x-request-id"),
        user_agent=request.headers.get("user-agent"),
        outcome="success",
        details={"target_log_id": str(log_id), "target_action": entry.action},
    )
    await db.commit()

    return RevealIPResponse(
        id=entry.id,
        ip_address=entry.ip_address,
        revealed_by=admin_user.id,
        revealed_at=revealed_at,
    )


@router.get(
    "/export",
    summary="Export filtered audit logs as a safe streaming CSV",
)
@limiter.limit("10/minute")
async def export_audit_log_csv(
    request: Request,
    user: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    resource: Optional[str] = Query(None),
    outcome: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    search: Optional[str] = Query(None),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """
    Streams audit log records as a sanitized CSV.
    Neutralizes formula injection and prepends an audit metadata comment header.
    Admin role only. Rate limited to 10 exports per minute per tenant.
    """
    # Build query
    stmt = (
        select(AuditLog)
        .options(selectinload(AuditLog.user), selectinload(AuditLog.tenant))
        .where(AuditLog.tenant_id == admin_user.tenant_id)
        .order_by(desc(AuditLog.timestamp))
        .limit(10000)  # Row cap for safety
    )

    if action:
        stmt = stmt.where(AuditLog.action == action.strip().upper())
    if outcome and outcome.lower() in ("success", "denied", "error"):
        stmt = stmt.where(AuditLog.outcome == outcome.lower())
    if resource:
        stmt = stmt.where(AuditLog.resource.ilike(f"%{resource.strip()}%"))
    if start_date:
        stmt = stmt.where(AuditLog.timestamp >= start_date)
    if end_date:
        stmt = stmt.where(AuditLog.timestamp <= end_date)
    if search:
        stmt = stmt.where(
            or_(
                AuditLog.action.ilike(f"%{search.strip()}%"),
                AuditLog.resource.ilike(f"%{search.strip()}%"),
            )
        )
    if user:
        try:
            u_uuid = uuid.UUID(user.strip())
            stmt = stmt.where(AuditLog.user_id == u_uuid)
        except ValueError:
            stmt = stmt.join(User, AuditLog.user_id == User.id, isouter=True).where(
                User.email.ilike(f"%{user.strip()}%")
            )

    rows = (await db.execute(stmt)).scalars().all()

    # Log export event
    await log_audit_event(
        action=ACTION_AUDIT_LOG_EXPORT,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource="audit-log/export",
        ip_address=request.client.host if request.client else None,
        request_id=request.headers.get("x-request-id"),
        user_agent=request.headers.get("user-agent"),
        outcome="success",
        details={"exported_rows": len(rows), "action_filter": action, "outcome_filter": outcome},
    )
    await db.commit()

    tenant_name = admin_user.tenant.name if admin_user.tenant else "Institution"
    gen_time = datetime.now(timezone.utc).isoformat()

    async def generate_csv() -> AsyncGenerator[str, None]:
        # Header comments block
        yield f"# Inclusion Analytics Platform - Audit Governance Log Export\n"
        yield f"# Generated: {gen_time}\n"
        yield f"# Institution: {tenant_name} ({admin_user.tenant_id})\n"
        yield f"# Exported By: {admin_user.email} ({admin_user.id})\n"
        yield f"# Notice: Audit logs are immutable and strictly tenant-isolated.\n"
        yield (
            "# Disclaimer: A decision-support tool, not a decision. Explanations reflect statistical "
            "associations observed in historical organizational data, not personal causality. Protected "
            "demographic characteristics (gender, ethnicity) are strictly excluded from all models. "
            "This information supports human judgment and never makes automated employment decisions.\n"
        )

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Event_ID",
            "Timestamp_UTC",
            "Action",
            "Outcome",
            "Actor_Email",
            "Resource",
            "IP_Address_Masked",
            "Request_ID",
            "User_Agent",
        ])
        yield output.getvalue()
        output.seek(0)
        output.truncate(0)

        for r in rows:
            actor = r.user.email if r.user else "System"
            masked_ip = mask_ip_address(r.ip_address) or ""
            writer.writerow([
                _sanitize_csv_value(r.id),
                _sanitize_csv_value(r.timestamp.isoformat() if r.timestamp else ""),
                _sanitize_csv_value(r.action),
                _sanitize_csv_value(r.outcome),
                _sanitize_csv_value(actor),
                _sanitize_csv_value(r.resource or ""),
                _sanitize_csv_value(masked_ip),
                _sanitize_csv_value(r.request_id or ""),
                _sanitize_csv_value(r.user_agent or ""),
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

    filename = f"audit_log_{admin_user.tenant_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        generate_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

