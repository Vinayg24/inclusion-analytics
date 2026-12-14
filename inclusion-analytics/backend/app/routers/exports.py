"""
Safe Export router — streaming, tamper-resistant CSV exports for metrics and alerts.
Enforces:
1. Strict Admin-only RBAC (403 for Viewer).
2. Primary (k < 5) and complementary privacy suppression (no small counts/values leaked).
3. CSV formula injection neutralization (prefix '=, +, -, @, \\t, \\r' with apostrophe).
4. Standardized header comment block with ethical decision-support disclaimer.
5. Row caps (10,000 max) and streaming responses.
6. Rate limiting (10 exports / min per tenant).
7. Absolute prohibition of individual prediction or employee-level exports.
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
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.limiter import limiter
from app.dependencies import get_db
from app.middleware.rbac import require_admin
from app.models.alert import Alert
from app.models.dataset import Dataset
from app.models.metric import (
    MetricAttrition,
    MetricPayGap,
    MetricPromotionGap,
    MetricRepresentation,
)
from app.models.tenant import Tenant
from app.models.user import User
from app.models.dataset_source import DatasetSource
from app.services.audit_service import (
    ACTION_EXPORT_ALERTS,
    ACTION_EXPORT_METRICS,
    log_audit_event,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/export", tags=["exports"])

DISCLAIMER_TEXT = (
    "A decision-support tool, not a decision. Explanations reflect statistical associations observed "
    "in historical organizational data, not personal causality. Protected demographic characteristics "
    "(gender, ethnicity) are strictly excluded from all models. This information supports human judgment "
    "and never makes automated employment decisions."
)


def _sanitize_csv_cell(value: Any) -> str:
    """Neutralize formula injection by prefixing dangerous characters with an apostrophe."""
    if value is None:
        return ""
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{text}"
    return text


@router.get(
    "/metrics.csv",
    summary="Export aggregated institutional & departmental metrics as a safe CSV",
)
@limiter.limit("10/minute")
async def export_metrics_csv(
    request: Request,
    dataset_id: Optional[uuid.UUID] = Query(None, description="Dataset snapshot ID"),
    dimension: str = Query("all", description="Demographic dimension: gender, ethnicity, or all"),
    department: Optional[str] = Query(None, description="Department name, or None for institutional"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """
    Streams aggregated inclusion metrics as a sanitized CSV.
    Small cells (k < 5) have their values and headcounts suppressed.
    Admin role only.
    """
    # 1. Resolve dataset
    if dataset_id:
        ds_stmt = select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.tenant_id == admin_user.tenant_id,
        )
    else:
        ds_stmt = (
            select(Dataset)
            .where(
                Dataset.tenant_id == admin_user.tenant_id,
                Dataset.status.in_(["completed", "ready"]),
            )
            .order_by(Dataset.uploaded_at.desc())
            .limit(1)
        )
    dataset = (await db.execute(ds_stmt)).scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No completed dataset snapshot found for your institution.",
        )

    # 2. Query metric tables
    rows_to_export: list[dict[str, Any]] = []

    for metric_name, model_cls in [
        ("representation", MetricRepresentation),
        ("promotion_gap", MetricPromotionGap),
        ("pay_gap", MetricPayGap),
        ("attrition", MetricAttrition),
    ]:
        stmt = select(model_cls).where(
            model_cls.tenant_id == admin_user.tenant_id,
            model_cls.dataset_id == dataset.id,
        )
        if department:
            stmt = stmt.where(model_cls.department == department)
        if dimension and dimension != "all":
            stmt = stmt.where(model_cls.dimension == dimension)

        results = (await db.execute(stmt)).scalars().all()
        for r in results:
            is_suppressed = getattr(r, "is_suppressed", False) or (r.group_size is not None and 0 < r.group_size < 5)
            rows_to_export.append({
                "metric": metric_name,
                "department": r.department or "All Institution",
                "dimension": r.dimension,
                "group": r.group_key,
                "group_size": "[SUPPRESSED]" if is_suppressed else (r.group_size if r.group_size is not None else ""),
                "value": "[SUPPRESSED]" if is_suppressed else (f"{r.value:.4f}" if r.value is not None else ""),
                "suppressed": is_suppressed,
            })

    # 3. Log audit event
    await log_audit_event(
        action=ACTION_EXPORT_METRICS,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"export/metrics.csv?dataset_id={dataset.id}",
        ip_address=request.client.host if request.client else None,
        request_id=request.headers.get("x-request-id"),
        user_agent=request.headers.get("user-agent"),
        outcome="success",
        details={
            "dataset_id": str(dataset.id),
            "dimension": dimension,
            "department": department,
            "exported_rows": len(rows_to_export),
        },
    )
    await db.commit()

    tenant_stmt = select(Tenant).where(Tenant.id == admin_user.tenant_id)
    tenant = (await db.execute(tenant_stmt)).scalar_one_or_none()
    tenant_name = tenant.name if tenant else "Institution"

    # Check for external public data source & licensing attribution
    src_stmt = select(DatasetSource).where(DatasetSource.dataset_id == dataset.id)
    source = (await db.execute(src_stmt)).scalar_one_or_none()

    gen_time = datetime.now(timezone.utc).isoformat()

    async def generate_csv() -> AsyncGenerator[str, None]:
        # Comment header block
        yield f"# Inclusion Analytics Platform - Institutional Metrics Export\n"
        yield f"# Generated: {gen_time}\n"
        yield f"# Institution: {tenant_name} ({admin_user.tenant_id})\n"
        yield f"# Dataset ID: {dataset.id} ({dataset.filename})\n"
        yield f"# Data Provenance: {dataset.data_provenance}\n"
        if source:
            yield f"# Data Source: {source.source_name} (v{source.source_version})\n"
            yield f"# Licence: {source.licence}\n"
            yield f"# Attribution: {source.attribution_text}\n"
        yield f"# Filters: dimension={dimension}, department={department or 'All'}\n"
        yield f"# Privacy Notice: Groups with fewer than 5 people are suppressed to protect individual confidentiality.\n"
        yield f"# Disclaimer: {DISCLAIMER_TEXT}\n"

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Metric",
            "Department",
            "Dimension",
            "Group",
            "Headcount",
            "Value",
            "Suppressed",
        ])
        yield output.getvalue()
        output.seek(0)
        output.truncate(0)

        for item in rows_to_export[:10000]:  # Cap at 10,000 rows
            writer.writerow([
                _sanitize_csv_cell(item["metric"]),
                _sanitize_csv_cell(item["department"]),
                _sanitize_csv_cell(item["dimension"]),
                _sanitize_csv_cell(item["group"]),
                _sanitize_csv_cell(item["group_size"]),
                _sanitize_csv_cell(item["value"]),
                _sanitize_csv_cell(str(item["suppressed"]).lower()),
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

    filename = f"metrics_export_{admin_user.tenant_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        generate_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/alerts.csv",
    summary="Export institutional alerts as a safe CSV",
)
@limiter.limit("10/minute")
async def export_alerts_csv(
    request: Request,
    dataset_id: Optional[uuid.UUID] = Query(None, description="Dataset snapshot ID"),
    status_filter: Optional[str] = Query(None, alias="status", description="open, acknowledged, resolved"),
    severity: Optional[str] = Query(None, description="action, watch, info"),
    alert_type: Optional[str] = Query(None, alias="type", description="Alert rule type"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """
    Streams institutional alerts as a sanitized CSV.
    Neutralizes formula injection and prepends an audit metadata header.
    Admin role only.
    """
    stmt = (
        select(Alert)
        .where(Alert.tenant_id == admin_user.tenant_id)
        .order_by(desc(Alert.created_at))
        .limit(10000)
    )

    if dataset_id:
        stmt = stmt.where(Alert.dataset_id == dataset_id)
    if status_filter:
        stmt = stmt.where(Alert.status == status_filter.lower())
    if severity:
        stmt = stmt.where(Alert.severity == severity.lower())
    if alert_type:
        stmt = stmt.where(Alert.type == alert_type.lower())

    alerts = (await db.execute(stmt)).scalars().all()

    # Log audit event
    await log_audit_event(
        action=ACTION_EXPORT_ALERTS,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource="export/alerts.csv",
        ip_address=request.client.host if request.client else None,
        request_id=request.headers.get("x-request-id"),
        user_agent=request.headers.get("user-agent"),
        outcome="success",
        details={
            "exported_rows": len(alerts),
            "status_filter": status_filter,
            "severity_filter": severity,
            "type_filter": alert_type,
        },
    )
    await db.commit()

    tenant_stmt = select(Tenant).where(Tenant.id == admin_user.tenant_id)
    tenant = (await db.execute(tenant_stmt)).scalar_one_or_none()
    tenant_name = tenant.name if tenant else "Institution"
    gen_time = datetime.now(timezone.utc).isoformat()

    async def generate_csv() -> AsyncGenerator[str, None]:
        # Comment header block
        yield f"# Inclusion Analytics Platform - Institutional Alerts Export\n"
        yield f"# Generated: {gen_time}\n"
        yield f"# Institution: {tenant_name} ({admin_user.tenant_id})\n"
        yield f"# Privacy Notice: Groups with fewer than 5 people are suppressed to protect individual confidentiality.\n"
        yield f"# Disclaimer: {DISCLAIMER_TEXT}\n"

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Alert_ID",
            "Severity",
            "Status",
            "Type",
            "Title",
            "Department",
            "Dimension",
            "Group",
            "Value",
            "Threshold",
            "First_Seen_UTC",
            "Last_Seen_UTC",
        ])
        yield output.getvalue()
        output.seek(0)
        output.truncate(0)

        for a in alerts:
            scope = a.scope or {}
            dept = scope.get("department") or "All Institution"
            dim = scope.get("dimension") or ""
            grp = scope.get("group_key") or ""

            writer.writerow([
                _sanitize_csv_cell(a.id),
                _sanitize_csv_cell(a.severity),
                _sanitize_csv_cell(a.status),
                _sanitize_csv_cell(a.type),
                _sanitize_csv_cell(a.title),
                _sanitize_csv_cell(dept),
                _sanitize_csv_cell(dim),
                _sanitize_csv_cell(grp),
                _sanitize_csv_cell(f"{a.value:.4f}" if a.value is not None else ""),
                _sanitize_csv_cell(f"{a.threshold:.4f}" if a.threshold is not None else ""),
                _sanitize_csv_cell(a.first_seen_at.isoformat() if a.first_seen_at else ""),
                _sanitize_csv_cell(a.last_seen_at.isoformat() if a.last_seen_at else ""),
            ])
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

    filename = f"alerts_export_{admin_user.tenant_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        generate_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/predictions.csv")
@router.get("/employees.csv")
async def block_individual_predictions_export():
    """
    Strict defense-in-depth: individual-level prediction and employee exports are
    prohibited in any bulk format to uphold statistical privacy (Requirement R1/R4).
    """
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Individual employee risk predictions and explanations cannot be exported in bulk to protect employee privacy.",
    )

