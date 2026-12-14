"""
Inclusion Reports Router — Admin-only on-demand and scheduled executive reports.

Exposes:
- POST /reports: Enqueue asynchronous PDF & DOCX report generation
- GET /reports: List past reports within tenant retention period
- GET /reports/schedule: Retrieve optional monthly cron schedule configuration
- PUT /reports/schedule: Update optional monthly cron schedule configuration
- GET /reports/{report_id}: Inspect report job status and receive expiring signed links
- GET /reports/{report_id}/download: Download PDF/DOCX via Admin JWT + tenant check + expiring HMAC signature
"""
from __future__ import annotations

import logging
import os
import uuid
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.limiter import limiter
from app.dependencies import get_db
from app.middleware.rbac import require_admin
from app.models.report import InclusionReport
from app.models.user import User
from app.schemas.report import (
    ReportGenerateRequest,
    ReportListResponse,
    ReportResponse,
    ReportScheduleConfig,
)
from app.services.audit_service import (
    ACTION_REPORT_DOWNLOADED,
    ACTION_REPORT_VIEWED,
    log_audit_event,
)
from app.services.report_service import (
    create_queued_report,
    execute_report_job,
    get_schedule_for_tenant,
    list_tenant_reports,
    serialize_report,
    update_schedule_for_tenant,
    verify_signed_download_params,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post(
    "",
    response_model=ReportResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Generate an Inclusion Report (PDF & DOCX) in background (Admin only)",
)
@limiter.limit("10/minute")
async def generate_report_endpoint(
    request: Request,
    payload: ReportGenerateRequest,
    background_tasks: BackgroundTasks,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """
    Enqueues an asynchronous background job to compile and render an executive
    Inclusion Report strictly using the privacy-protected service layer.
    Admin role required.
    """
    if not payload.confirm_aggregate_only:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit confirmation that report contains aggregate data only is required.",
        )

    try:
        report = await create_queued_report(
            db=db,
            tenant_id=admin_user.tenant_id,
            user_id=admin_user.id,
            dataset_id=payload.dataset_id,
            period_label=payload.period_label,
            sections=payload.sections,
            formats=list(payload.formats),
            trigger_type="on_demand",
        )
        await db.commit()
    except ValueError as val_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(val_err))

    # Derive AsyncEngine session factory bound to the active request's engine so tests & prod share engine
    raw_bind = db.get_bind()
    async_bind = raw_bind if isinstance(raw_bind, AsyncEngine) else AsyncEngine(raw_bind)
    session_factory = async_sessionmaker(
        bind=async_bind,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    background_tasks.add_task(execute_report_job, report.id, admin_user.tenant_id, session_factory)

    return serialize_report(report)


@router.get(
    "",
    response_model=ReportListResponse,
    status_code=status.HTTP_200_OK,
    summary="List past Inclusion Reports within tenant retention window (Admin only)",
)
@limiter.limit("30/minute")
async def list_reports_endpoint(
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ReportListResponse:
    """Lists institutional Inclusion Reports within tenant retention window. Admin role required."""
    res = await list_tenant_reports(
        db=db,
        tenant_id=admin_user.tenant_id,
        limit=limit,
        offset=offset,
    )
    await log_audit_event(
        action=ACTION_REPORT_VIEWED,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource="reports",
        details={"total": res.total, "retention_months": res.retention_months},
    )
    await db.commit()
    return res


@router.get(
    "/schedule",
    response_model=ReportScheduleConfig,
    status_code=status.HTTP_200_OK,
    summary="Get monthly report generation schedule (Admin only)",
)
async def get_report_schedule_endpoint(
    admin_user: User = Depends(require_admin),
) -> ReportScheduleConfig:
    """Retrieve the tenant's optional monthly report generation schedule. Admin role required."""
    return get_schedule_for_tenant(admin_user.tenant)


@router.put(
    "/schedule",
    response_model=ReportScheduleConfig,
    status_code=status.HTTP_200_OK,
    summary="Configure monthly report generation schedule (Admin only)",
)
@limiter.limit("15/minute")
async def update_report_schedule_endpoint(
    request: Request,
    payload: ReportScheduleConfig,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ReportScheduleConfig:
    """Enable, disable, or update the tenant's idempotent monthly schedule. Admin role required."""
    updated = await update_schedule_for_tenant(
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        config=payload,
    )
    return updated


@router.get(
    "/{report_id}",
    response_model=ReportResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Inclusion Report status and expiring download links (Admin only)",
)
@limiter.limit("60/minute")
async def get_report_detail_endpoint(
    request: Request,
    report_id: uuid.UUID,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """Inspect a specific Inclusion Report job and fetch fresh expiring signed links."""
    report = await db.get(InclusionReport, report_id)
    if not report or report.tenant_id != admin_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inclusion report not found.",
        )
    return serialize_report(report)


@router.get(
    "/{report_id}/download",
    summary="Download Inclusion Report PDF or DOCX via expiring signed link (Admin only)",
)
@limiter.limit("30/minute")
async def download_report_endpoint(
    request: Request,
    report_id: uuid.UUID,
    format: str = Query(..., description="'pdf' or 'docx'"),
    expires: int = Query(..., description="Unix timestamp when signed link expires"),
    signature: str = Query(..., description="HMAC-SHA256 signature"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """
    Streams the generated PDF or DOCX artifact. Enforces:
    1. Admin RBAC role check.
    2. Tenant ownership isolation (report.tenant_id == admin_user.tenant_id).
    3. Valid non-expired HMAC-SHA256 signature.
    4. Retention window check.
    """
    norm_fmt = format.strip().lower()
    if norm_fmt not in ("pdf", "docx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid format. Supported values are 'pdf' and 'docx'.",
        )

    report = await db.get(InclusionReport, report_id)
    if not report or report.tenant_id != admin_user.tenant_id:
        await log_audit_event(
            action=ACTION_REPORT_DOWNLOADED,
            db=db,
            tenant_id=admin_user.tenant_id,
            user_id=admin_user.id,
            resource=f"reports/{report_id}/download",
            outcome="denied",
            details={"reason": "tenant_mismatch_or_not_found", "format": norm_fmt},
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied or inclusion report not found.",
        )

    valid_sig, code = verify_signed_download_params(
        report_id=report.id,
        tenant_id=admin_user.tenant_id,
        fmt=norm_fmt,
        expires=expires,
        signature=signature,
    )
    if not valid_sig:
        await log_audit_event(
            action=ACTION_REPORT_DOWNLOADED,
            db=db,
            tenant_id=admin_user.tenant_id,
            user_id=admin_user.id,
            resource=f"reports/{report.id}/download",
            outcome="denied",
            details={"reason": code, "format": norm_fmt},
        )
        await db.commit()
        msg = (
            "Download link has expired. Refresh the report status to obtain a new signed link."
            if code == "REPORT_LINK_EXPIRED"
            else "Invalid or tampered download signature."
        )
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=msg)

    if report.status != "succeeded":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Report cannot be downloaded in '{report.status}' status.",
        )

    file_path = report.pdf_path if norm_fmt == "pdf" else report.docx_path
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Requested {norm_fmt.upper()} artifact is unavailable.",
        )

    with open(file_path, "rb") as f:
        content = f.read()

    await log_audit_event(
        action=ACTION_REPORT_DOWNLOADED,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"reports/{report.id}/download?format={norm_fmt}",
        outcome="success",
        details={"format": norm_fmt, "bytes": len(content)},
    )
    await db.commit()

    media_type = (
        "application/pdf"
        if norm_fmt == "pdf"
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    safe_period = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in report.period_label)
    filename = f"inclusion_report_{safe_period}_{str(report.id)[:8]}.{norm_fmt}"

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
