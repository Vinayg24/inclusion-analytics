"""
Inclusion Report Service — orchestrates background job lifecycle, storage,
expiring HMAC signed download URLs, retention enforcement, and idempotent monthly cron scheduling.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import logging
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy import delete, desc, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from sqlalchemy.orm.attributes import flag_modified

from app.config import get_settings
from app.core.job_tracker import complete_job, register_job, start_job
from app.core.log_scrubber import scrub_sensitive_data
from app.models.dataset import Dataset
from app.models.report import InclusionReport
from app.models.tenant import Tenant
from app.schemas.report import (
    ALL_REPORT_SECTIONS,
    ReportDownloadLinks,
    ReportListResponse,
    ReportResponse,
    ReportScheduleConfig,
)
from app.services.audit_service import (
    ACTION_REPORT_FAILED,
    ACTION_REPORT_GENERATED,
    ACTION_REPORT_REQUESTED,
    ACTION_REPORT_SCHEDULE_UPDATED,
    log_audit_event,
)
from app.services.report_chart_service import generate_report_charts
from app.services.report_data_service import gather_report_data
from app.services.report_renderer_service import render_docx_report, render_pdf_report

logger = logging.getLogger(__name__)


def get_tenant_retention_months(tenant: Optional[Tenant]) -> int:
    """Resolve data retention window in months from tenant settings (default 12)."""
    if not tenant or not tenant.settings:
        return 12
    try:
        months = int(tenant.settings.get("data_retention_months", 12))
        return max(1, min(120, months))
    except (TypeError, ValueError):
        return 12


def _ensure_storage_dir(tenant_id: uuid.UUID) -> Path:
    settings = get_settings()
    base = Path(settings.report_storage_dir)
    tenant_dir = base / str(tenant_id)
    tenant_dir.mkdir(parents=True, exist_ok=True)
    return tenant_dir


def _sign_download_token(
    report_id: uuid.UUID,
    tenant_id: uuid.UUID,
    fmt: str,
    expires: int,
) -> str:
    """Compute HMAC-SHA256 signature binding report ID, tenant ID, format, and expiration timestamp."""
    settings = get_settings()
    message = f"{report_id}:{tenant_id}:{fmt}:{expires}".encode("utf-8")
    secret = settings.secret_key.encode("utf-8")
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def verify_signed_download_params(
    report_id: uuid.UUID,
    tenant_id: uuid.UUID,
    fmt: str,
    expires: int,
    signature: str,
) -> Tuple[bool, str]:
    """
    Validate expiring signed download parameters.
    Returns (is_valid, error_code).
    """
    now_ts = int(time.time())
    if expires < now_ts:
        return False, "REPORT_LINK_EXPIRED"

    expected = _sign_download_token(report_id, tenant_id, fmt, expires)
    if not hmac.compare_digest(expected, signature or ""):
        return False, "REPORT_INVALID_SIGNATURE"

    return True, "OK"


def build_download_links(report: InclusionReport) -> Optional[ReportDownloadLinks]:
    """Generate fresh expiring signed download paths for a succeeded report."""
    if report.status != "succeeded":
        return None
    settings = get_settings()
    ttl = settings.report_link_ttl_seconds
    expires_ts = int(time.time()) + ttl
    expires_dt = datetime.fromtimestamp(expires_ts, tz=timezone.utc)

    pdf_url = None
    docx_url = None
    if report.pdf_path and os.path.exists(report.pdf_path):
        sig = _sign_download_token(report.id, report.tenant_id, "pdf", expires_ts)
        pdf_url = f"/reports/{report.id}/download?format=pdf&expires={expires_ts}&signature={sig}"
    if report.docx_path and os.path.exists(report.docx_path):
        sig = _sign_download_token(report.id, report.tenant_id, "docx", expires_ts)
        docx_url = f"/reports/{report.id}/download?format=docx&expires={expires_ts}&signature={sig}"

    if not pdf_url and not docx_url:
        return None

    return ReportDownloadLinks(pdf=pdf_url, docx=docx_url, expires_at=expires_dt)


def serialize_report(report: InclusionReport) -> ReportResponse:
    """Convert ORM model to API response with fresh expiring signed download links."""
    return ReportResponse(
        id=report.id,
        tenant_id=report.tenant_id,
        dataset_id=report.dataset_id,
        title=report.title,
        period_label=report.period_label,
        status=report.status,  # type: ignore[arg-type]
        trigger_type=report.trigger_type,  # type: ignore[arg-type]
        data_provenance=report.data_provenance,
        sections=list(report.sections or []),
        formats=list(report.formats or []),
        suppressed_groups_count=report.suppressed_groups_count,
        error_message=report.error_message,
        download_links=build_download_links(report),
        expires_at=report.expires_at,
        created_at=report.created_at,
        completed_at=report.completed_at,
    )


async def create_queued_report(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    user_id: Optional[uuid.UUID],
    dataset_id: Optional[uuid.UUID],
    period_label: str,
    sections: List[str],
    formats: List[str],
    trigger_type: str = "on_demand",
    idempotency_key: Optional[str] = None,
) -> InclusionReport:
    """Create and persist a report job record in queued status."""
    tenant = await db.get(Tenant, tenant_id)
    if not tenant:
        raise ValueError("Tenant not found.")

    # Resolve latest completed dataset if omitted (to populate provenance/title early)
    resolved_ds = None
    if dataset_id:
        ds_stmt = select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.tenant_id == tenant_id,
        )
        resolved_ds = (await db.execute(ds_stmt)).scalar_one_or_none()
    else:
        ds_stmt = (
            select(Dataset)
            .where(Dataset.tenant_id == tenant_id, Dataset.status.in_(["completed", "ready"]))
            .order_by(Dataset.uploaded_at.desc())
            .limit(1)
        )
        resolved_ds = (await db.execute(ds_stmt)).scalar_one_or_none()

    retention_months = get_tenant_retention_months(tenant)
    now_utc = datetime.now(timezone.utc)
    expires_at = now_utc + timedelta(days=retention_months * 30)

    report = InclusionReport(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        dataset_id=resolved_ds.id if resolved_ds else dataset_id,
        created_by_user_id=user_id,
        title=f"{tenant.name} — Inclusion Report ({period_label})",
        period_label=period_label,
        status="queued",
        trigger_type=trigger_type,
        idempotency_key=idempotency_key,
        data_provenance=resolved_ds.data_provenance if resolved_ds else None,
        sections=sections,
        formats=formats,
        expires_at=expires_at,
    )
    db.add(report)

    await log_audit_event(
        action=ACTION_REPORT_REQUESTED,
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        resource=f"reports/{report.id}",
        details={
            "period_label": period_label,
            "sections": sections,
            "formats": formats,
            "trigger_type": trigger_type,
        },
    )
    await db.flush()
    return report


async def execute_report_job(
    report_id: uuid.UUID,
    tenant_id: uuid.UUID,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """
    Runs the report aggregation, chart rendering, and PDF/DOCX serialization
    in the background, updating InclusionReport state (running -> succeeded | failed).
    """
    job_id = await register_job(
        job_type="INCLUSION_REPORT_GENERATION",
        tenant_id=tenant_id,
        metadata={"report_id": str(report_id)},
    )
    await start_job(job_id)

    try:
        async with session_factory() as db:
            report = await db.get(InclusionReport, report_id)
            if not report or report.tenant_id != tenant_id:
                await complete_job(job_id, success=False, error="Report job record not found.")
                return

            report.status = "running"
            await db.commit()

            try:
                bundle = await gather_report_data(
                    db=db,
                    tenant_id=tenant_id,
                    dataset_id=report.dataset_id,
                    period_label=report.period_label,
                    sections=list(report.sections or ALL_REPORT_SECTIONS),
                )
                generate_report_charts(bundle)

                storage_dir = _ensure_storage_dir(tenant_id)
                pdf_path_str: Optional[str] = None
                docx_path_str: Optional[str] = None

                requested_formats = set(report.formats or ["pdf", "docx"])
                if "pdf" in requested_formats:
                    pdf_bytes = render_pdf_report(bundle)
                    pdf_file = storage_dir / f"{report.id}.pdf"
                    pdf_file.write_bytes(pdf_bytes)
                    pdf_path_str = str(pdf_file)

                if "docx" in requested_formats:
                    docx_bytes = render_docx_report(bundle)
                    docx_file = storage_dir / f"{report.id}.docx"
                    docx_file.write_bytes(docx_bytes)
                    docx_path_str = str(docx_file)

                report.status = "succeeded"
                report.data_provenance = bundle.data_provenance
                report.suppressed_groups_count = bundle.suppressed_groups_count
                report.pdf_path = pdf_path_str
                report.docx_path = docx_path_str
                report.error_message = None
                report.completed_at = datetime.now(timezone.utc)

                await log_audit_event(
                    action=ACTION_REPORT_GENERATED,
                    db=db,
                    tenant_id=tenant_id,
                    user_id=report.created_by_user_id,
                    resource=f"reports/{report.id}",
                    outcome="success",
                    details={
                        "formats": list(requested_formats),
                        "suppressed_groups_count": bundle.suppressed_groups_count,
                        "data_provenance": bundle.data_provenance,
                    },
                )
                await db.commit()
                await complete_job(job_id, success=True)

            except Exception as gen_exc:
                sanitized_err = scrub_sensitive_data(str(gen_exc))
                logger.exception("Report generation failed for report=%s: %s", report_id, sanitized_err)
                report.status = "failed"
                report.error_message = sanitized_err
                report.completed_at = datetime.now(timezone.utc)
                await log_audit_event(
                    action=ACTION_REPORT_FAILED,
                    db=db,
                    tenant_id=tenant_id,
                    user_id=report.created_by_user_id,
                    resource=f"reports/{report.id}",
                    outcome="error",
                    details={"error": sanitized_err[:240]},
                )
                await db.commit()
                await complete_job(job_id, success=False, error=sanitized_err)
    except Exception as outer_exc:
        logger.exception("Critical failure in report background worker for %s: %s", report_id, outer_exc)
        await complete_job(job_id, success=False, error=str(outer_exc))


async def purge_expired_reports_for_tenant(
    db: AsyncSession,
    tenant_id: uuid.UUID,
) -> int:
    """Remove report records and disk artifacts past expires_at."""
    now_utc = datetime.now(timezone.utc)
    exp_stmt = select(InclusionReport).where(
        InclusionReport.tenant_id == tenant_id,
        InclusionReport.expires_at.isnot(None),
        InclusionReport.expires_at <= now_utc,
    )
    expired_rows = (await db.execute(exp_stmt)).scalars().all()
    if not expired_rows:
        return 0

    for row in expired_rows:
        for p in (row.pdf_path, row.docx_path):
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
        await db.delete(row)

    await db.commit()
    return len(expired_rows)


async def list_tenant_reports(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    limit: int = 20,
    offset: int = 0,
) -> ReportListResponse:
    """Purge expired reports and list remaining tenant reports newest-first."""
    await purge_expired_reports_for_tenant(db, tenant_id)
    tenant = await db.get(Tenant, tenant_id)
    retention_months = get_tenant_retention_months(tenant)

    count_stmt = (
        select(func.count(InclusionReport.id))
        .where(InclusionReport.tenant_id == tenant_id)
    )
    total = (await db.execute(count_stmt)).scalar_one() or 0

    stmt = (
        select(InclusionReport)
        .where(InclusionReport.tenant_id == tenant_id)
        .order_by(desc(InclusionReport.created_at))
        .offset(offset)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return ReportListResponse(
        items=[serialize_report(r) for r in rows],
        total=int(total),
        retention_months=retention_months,
    )


def get_schedule_for_tenant(tenant: Optional[Tenant]) -> ReportScheduleConfig:
    """Read monthly report schedule configuration from Tenant.settings."""
    raw = (tenant.settings or {}).get("monthly_report_schedule") if tenant else None
    if not raw or not isinstance(raw, dict):
        return ReportScheduleConfig()
    return ReportScheduleConfig(
        enabled=bool(raw.get("enabled", False)),
        day_of_month=int(raw.get("day_of_month", 1)),
        hour_utc=int(raw.get("hour_utc", 6)),
        sections=list(raw.get("sections") or ALL_REPORT_SECTIONS),
        formats=list(raw.get("formats") or ["pdf", "docx"]),
    )


async def update_schedule_for_tenant(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    config: ReportScheduleConfig,
) -> ReportScheduleConfig:
    """Persist monthly report schedule configuration on Tenant.settings and log audit event."""
    tenant = await db.get(Tenant, tenant_id)
    if not tenant:
        raise ValueError("Tenant not found.")

    new_settings = dict(tenant.settings or {})
    new_settings["monthly_report_schedule"] = config.model_dump()
    tenant.settings = new_settings
    flag_modified(tenant, "settings")

    await log_audit_event(
        action=ACTION_REPORT_SCHEDULE_UPDATED,
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        resource="reports/schedule",
        details=config.model_dump(),
    )
    await db.commit()
    return config


async def run_scheduled_monthly_reports(
    db: AsyncSession,
    session_factory: async_sessionmaker[AsyncSession],
    now: Optional[datetime] = None,
) -> List[uuid.UUID]:
    """
    Cron-style idempotent monthly report runner.
    For every active tenant with monthly_report_schedule.enabled == True where the
    configured day_of_month/hour_utc has been reached for the current month, creates and
    executes at most ONE report per calendar month using unique idempotency_key
    `monthly:{tenant_id}:{YYYY-MM}`.
    """
    now_utc = now or datetime.now(timezone.utc)
    month_key = now_utc.strftime("%Y-%m")
    period_label = f"Monthly Scheduled ({now_utc.strftime('%B %Y')})"

    tenants = (await db.execute(select(Tenant).where(Tenant.deletion_status == "active"))).scalars().all()
    triggered_ids: List[uuid.UUID] = []

    for tenant in tenants:
        sched = get_schedule_for_tenant(tenant)
        if not sched.enabled:
            continue
        if now_utc.day < sched.day_of_month:
            continue
        if now_utc.day == sched.day_of_month and now_utc.hour < sched.hour_utc:
            continue

        idem_key = f"monthly:{tenant.id}:{month_key}"
        existing_stmt = select(InclusionReport.id).where(InclusionReport.idempotency_key == idem_key)
        existing_id = (await db.execute(existing_stmt)).scalar_one_or_none()
        if existing_id is not None:
            continue  # Idempotent skip: monthly report already triggered this period

        try:
            report = await create_queued_report(
                db=db,
                tenant_id=tenant.id,
                user_id=None,
                dataset_id=None,
                period_label=period_label,
                sections=sched.sections,
                formats=sched.formats,
                trigger_type="scheduled_monthly",
                idempotency_key=idem_key,
            )
            await db.commit()
            await execute_report_job(report.id, tenant.id, session_factory)
            triggered_ids.append(report.id)
        except IntegrityError:
            await db.rollback()
            continue
        except Exception as exc:
            logger.error("Scheduled monthly report failed for tenant=%s: %s", tenant.id, exc)
            await db.rollback()

    return triggered_ids
