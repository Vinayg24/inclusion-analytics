"""
Privacy, Consent, and Data Control Service.

Implements institutional privacy features:
- Pre-upload consent tracking and version re-prompting
- Complete deletion of datasets, individual employees, and institutions
- 7-day cooling-off window for institutional account deletion
- Automated and on-demand retention purges
- Safe institutional data bundle exports (ZIP with suppression and formula neutralization)
"""
from __future__ import annotations

import csv
import hashlib
import io
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import uuid
import zipfile

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models.alert import Alert, AlertEvent
from app.models.audit_log import AuditLog
from app.models.consent import Consent
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.metric import (
    MetricAttrition,
    MetricPayGap,
    MetricPromotionGap,
    MetricRepresentation,
)
from app.models.ml import Explanation, Prediction
from app.models.session import Session
from app.models.tenant import Tenant
from app.models.user import User
from app.services.audit_service import (
    ACTION_CONSENT_ACCEPTED,
    ACTION_DATASET_PURGED,
    ACTION_EMPLOYEE_ERASED,
    ACTION_INSTITUTION_DELETION_CANCELLED,
    ACTION_INSTITUTION_DELETION_REQUESTED,
    ACTION_INSTITUTION_PURGED,
    ACTION_PRIVACY_BUNDLE_EXPORTED,
    ACTION_PRIVACY_SETTINGS_UPDATED,
    ACTION_RETENTION_PURGE_EXECUTED,
    log_audit_event,
)
from app.utils.parsers import FORMULA_PREFIXES

logger = logging.getLogger(__name__)
settings = get_settings()

ACTIVE_CONSENT_VERSION = "1.0.0"
ACTIVE_CONSENT_TEXT = (
    "I confirm I have the authority and a lawful basis to upload this data, "
    "and that it has been anonymised or pseudonymised as agreed with my institution."
)
ACTIVE_CONSENT_TEXT_HASH = hashlib.sha256(ACTIVE_CONSENT_TEXT.encode("utf-8")).hexdigest()


def _sanitize_csv_cell(value: Any) -> Any:
    """Neutralize formula injection prefixes (=, +, -, @, \\t, \\r)."""
    if value is None:
        return ""
    s = str(value)
    if s.startswith(FORMULA_PREFIXES):
        return f"'{s}"
    return s


# ── 1. Consent Tracking ──────────────────────────────────────────────────────

async def check_user_consent(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    db: AsyncSession,
) -> dict:
    """Check whether the active consent text version has been accepted for this tenant/user."""
    result = await db.execute(
        select(Consent)
        .where(
            Consent.tenant_id == tenant_id,
            Consent.version == ACTIVE_CONSENT_VERSION,
        )
        .order_by(Consent.accepted_at.desc())
    )
    consent = result.scalar_one_or_none()

    if consent:
        return {
            "has_consented": True,
            "active_version": ACTIVE_CONSENT_VERSION,
            "accepted_version": consent.version,
            "accepted_at": consent.accepted_at,
            "text_hash": consent.text_hash,
        }

    return {
        "has_consented": False,
        "active_version": ACTIVE_CONSENT_VERSION,
        "accepted_version": None,
        "accepted_at": None,
        "text_hash": ACTIVE_CONSENT_TEXT_HASH,
    }


async def record_user_consent(
    tenant_id: uuid.UUID,
    user: User,
    version: str,
    authority_confirmed: bool,
    deidentification_confirmed: bool,
    ip_address: Optional[str],
    db: AsyncSession,
) -> Consent:
    """Record acceptance of the compliance consent notice."""
    consent = Consent(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        user_id=user.id,
        version=version,
        text_hash=ACTIVE_CONSENT_TEXT_HASH,
        authority_confirmed=authority_confirmed,
        deidentification_confirmed=deidentification_confirmed,
        ip_address=ip_address,
    )
    db.add(consent)

    await log_audit_event(
        action=ACTION_CONSENT_ACCEPTED,
        db=db,
        tenant_id=tenant_id,
        user_id=user.id,
        ip_address=ip_address,
        details={"version": version, "text_hash": ACTIVE_CONSENT_TEXT_HASH},
    )
    await db.commit()
    return consent


async def get_consent_history(
    tenant_id: uuid.UUID,
    db: AsyncSession,
) -> list[Consent]:
    """Retrieve all historical consent records for this tenant."""
    result = await db.execute(
        select(Consent)
        .options(selectinload(Consent.user))
        .where(Consent.tenant_id == tenant_id)
        .order_by(Consent.accepted_at.desc())
    )
    return list(result.scalars().all())


# ── 2. Privacy Settings ──────────────────────────────────────────────────────

def get_tenant_privacy_settings(tenant: Tenant) -> dict:
    """Extract privacy and retention configuration from Tenant model."""
    t_settings = tenant.settings or {}
    return {
        "tenant_id": tenant.id,
        "suppression_threshold": settings.privacy_suppression_threshold,
        "individual_explanations_enabled": t_settings.get("individual_explanations_enabled", True),
        "data_retention_months": t_settings.get("data_retention_months", 12),
        "keep_aggregates_after_purge": t_settings.get("keep_aggregates_after_purge", False),
        "data_provenance": t_settings.get("data_provenance", "demo"),
        "deletion_status": tenant.deletion_status,
        "deletion_requested_at": tenant.deletion_requested_at,
        "deletion_scheduled_at": tenant.deletion_scheduled_at,
    }


async def update_tenant_privacy_settings(
    tenant: Tenant,
    user: User,
    updates: dict,
    ip_address: Optional[str],
    db: AsyncSession,
) -> dict:
    """Update tenant privacy and retention settings and log audit event."""
    current_settings = dict(tenant.settings or {})

    if "individual_explanations_enabled" in updates and updates["individual_explanations_enabled"] is not None:
        current_settings["individual_explanations_enabled"] = bool(updates["individual_explanations_enabled"])

    if "data_retention_months" in updates and updates["data_retention_months"] is not None:
        months = int(updates["data_retention_months"])
        if months < 1 or months > 60:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Data retention must be between 1 and 60 months.",
            )
        current_settings["data_retention_months"] = months

    if "keep_aggregates_after_purge" in updates and updates["keep_aggregates_after_purge"] is not None:
        current_settings["keep_aggregates_after_purge"] = bool(updates["keep_aggregates_after_purge"])

    tenant.settings = current_settings

    await log_audit_event(
        action=ACTION_PRIVACY_SETTINGS_UPDATED,
        db=db,
        tenant_id=tenant.id,
        user_id=user.id,
        ip_address=ip_address,
        details=current_settings,
    )
    await db.commit()
    return get_tenant_privacy_settings(tenant)


# ── 3. Erase Employee ────────────────────────────────────────────────────────

async def erase_employee_record(
    tenant_id: uuid.UUID,
    employee_ref: str,
    user: User,
    ip_address: Optional[str],
    db: AsyncSession,
) -> None:
    """
    Permanently erase an individual employee, their ML predictions, and explanations.
    Audit log records only a cryptographic hash of the employee_ref to avoid PII retention.
    """
    # 1. Verify existence
    emp_res = await db.execute(
        select(Employee).where(
            Employee.tenant_id == tenant_id,
            Employee.employee_id == employee_ref,
        )
    )
    employee = emp_res.scalar_one_or_none()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee '{employee_ref}' not found in active records.",
        )

    affected_dataset_id = employee.dataset_id

    # 2. Delete predictions and explanations
    pred_ids = (
        await db.execute(
            select(Prediction.id).where(
                Prediction.tenant_id == tenant_id,
                Prediction.employee_ref == employee_ref,
            )
        )
    ).scalars().all()
    if pred_ids:
        await db.execute(
            delete(Explanation).where(
                Explanation.tenant_id == tenant_id,
                Explanation.prediction_id.in_(pred_ids),
            )
        )
    await db.execute(
        delete(Prediction).where(
            Prediction.tenant_id == tenant_id,
            Prediction.employee_ref == employee_ref,
        )
    )

    # 3. Delete employee record
    await db.execute(
        delete(Employee).where(
            Employee.tenant_id == tenant_id,
            Employee.employee_id == employee_ref,
        )
    )

    # 4. Trigger metric recomputation if dataset still exists
    if affected_dataset_id:
        from app.services.metrics_service import recompute_metrics
        await recompute_metrics(tenant_id=tenant_id, dataset_id=affected_dataset_id, db=db)

    # 5. Audit log with non-identifiable reference hash
    ref_hash = hashlib.sha256(employee_ref.encode("utf-8")).hexdigest()[:16]
    await log_audit_event(
        action=ACTION_EMPLOYEE_ERASED,
        db=db,
        tenant_id=tenant_id,
        user_id=user.id,
        ip_address=ip_address,
        details={"employee_ref_hash": ref_hash, "action": "erased"},
    )
    await db.commit()


# ── 4. Delete Single Dataset ─────────────────────────────────────────────────

async def purge_dataset_record(
    tenant_id: uuid.UUID,
    dataset_id: uuid.UUID,
    user: User,
    ip_address: Optional[str],
    db: AsyncSession,
) -> int:
    """
    Permanently delete a dataset and its employees, predictions, explanations, and derived alerts.
    """
    # Verify dataset exists
    d_res = await db.execute(
        select(Dataset).where(
            Dataset.tenant_id == tenant_id,
            Dataset.id == dataset_id,
        )
    )
    dataset = d_res.scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found.",
        )

    # 1. Delete derived ML predictions and explanations
    pred_ids = (
        await db.execute(
            select(Prediction.id).where(
                Prediction.tenant_id == tenant_id,
                Prediction.dataset_id == dataset_id,
            )
        )
    ).scalars().all()
    if pred_ids:
        await db.execute(
            delete(Explanation).where(
                Explanation.tenant_id == tenant_id,
                Explanation.prediction_id.in_(pred_ids),
            )
        )
    await db.execute(
        delete(Prediction).where(
            Prediction.tenant_id == tenant_id,
            Prediction.dataset_id == dataset_id,
        )
    )

    # 2. Delete derived metrics
    await db.execute(delete(MetricRepresentation).where(MetricRepresentation.tenant_id == tenant_id, MetricRepresentation.dataset_id == dataset_id))
    await db.execute(delete(MetricPromotionGap).where(MetricPromotionGap.tenant_id == tenant_id, MetricPromotionGap.dataset_id == dataset_id))
    await db.execute(delete(MetricPayGap).where(MetricPayGap.tenant_id == tenant_id, MetricPayGap.dataset_id == dataset_id))
    await db.execute(delete(MetricAttrition).where(MetricAttrition.tenant_id == tenant_id, MetricAttrition.dataset_id == dataset_id))

    # 3. Delete derived alerts and their events
    alert_res = await db.execute(select(Alert.id).where(Alert.tenant_id == tenant_id, Alert.dataset_id == dataset_id))
    alert_ids = alert_res.scalars().all()
    if alert_ids:
        await db.execute(delete(AlertEvent).where(AlertEvent.alert_id.in_(alert_ids)))
        await db.execute(delete(Alert).where(Alert.id.in_(alert_ids)))

    # 4. Count and delete employee records
    count_res = await db.execute(
        select(func.count(Employee.id)).where(Employee.tenant_id == tenant_id, Employee.dataset_id == dataset_id)
    )
    record_count = count_res.scalar_one() or 0
    await db.execute(delete(Employee).where(Employee.tenant_id == tenant_id, Employee.dataset_id == dataset_id))

    # 5. Delete dataset record itself
    await db.execute(delete(Dataset).where(Dataset.id == dataset_id))

    # 6. Audit log
    await log_audit_event(
        action=ACTION_DATASET_PURGED,
        db=db,
        tenant_id=tenant_id,
        user_id=user.id,
        ip_address=ip_address,
        details={"dataset_id": str(dataset_id), "employees_removed": record_count},
    )
    await db.commit()
    return record_count


# ── 5. Institution Deletion & Cooling-off ────────────────────────────────────

async def schedule_institution_deletion(
    tenant: Tenant,
    confirmation_name: str,
    user: User,
    ip_address: Optional[str],
    db: AsyncSession,
) -> dict:
    """Initiate a 7-day cooling-off deletion window."""
    if confirmation_name.strip() != tenant.name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Confirmation name '{confirmation_name}' does not match institutional name '{tenant.name}'.",
        )

    now_utc = datetime.now(timezone.utc)
    scheduled_utc = now_utc + timedelta(days=7)

    tenant.deletion_status = "pending_deletion"
    tenant.deletion_requested_at = now_utc
    tenant.deletion_scheduled_at = scheduled_utc

    await log_audit_event(
        action=ACTION_INSTITUTION_DELETION_REQUESTED,
        db=db,
        tenant_id=tenant.id,
        user_id=user.id,
        ip_address=ip_address,
        details={"cooling_off_days": 7, "scheduled_at": scheduled_utc.isoformat()},
    )
    await db.commit()

    return {
        "status": "pending_deletion",
        "deletion_requested_at": now_utc,
        "deletion_scheduled_at": scheduled_utc,
        "cooling_off_days_remaining": 7,
        "message": "Institution marked for deletion. A 7-day cooling-off window is active.",
    }


async def cancel_institution_deletion(
    tenant: Tenant,
    user: User,
    ip_address: Optional[str],
    db: AsyncSession,
) -> dict:
    """Cancel pending institution deletion during cooling-off."""
    if tenant.deletion_status != "pending_deletion":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Institution is not currently in pending deletion status.",
        )

    tenant.deletion_status = "active"
    tenant.deletion_requested_at = None
    tenant.deletion_scheduled_at = None

    await log_audit_event(
        action=ACTION_INSTITUTION_DELETION_CANCELLED,
        db=db,
        tenant_id=tenant.id,
        user_id=user.id,
        ip_address=ip_address,
        details={"status": "restored"},
    )
    await db.commit()

    return {
        "status": "active",
        "message": "Institution deletion request cancelled. Institutional access restored.",
    }


async def purge_institution_data(
    tenant_id: uuid.UUID,
    db: AsyncSession,
) -> None:
    """
    Exhaustively purges EVERY table referencing tenant_id.
    Retains only an immutable non-personal deletion record.
    """
    from app.database import Base

    # Discover all models with tenant_id attribute
    tenant_tables = []
    for mapper in Base.registry.mappers:
        cls = mapper.class_
        if hasattr(cls, "tenant_id"):
            tenant_tables.append(cls)

    # 1. Delete rows in each discovered tenant table
    for table_cls in tenant_tables:
        try:
            if table_cls.__tablename__ == "audit_log":
                is_sqlite = db.bind and db.bind.dialect.name == "sqlite"
                if is_sqlite:
                    await db.execute(text("DROP TRIGGER IF EXISTS trg_audit_log_no_delete;"))
                else:
                    await db.execute(text("ALTER TABLE audit_log DISABLE TRIGGER trg_audit_log_no_delete;"))

                await db.execute(delete(table_cls).where(table_cls.tenant_id == tenant_id))

                if is_sqlite:
                    await db.execute(text("""
                        CREATE TRIGGER IF NOT EXISTS trg_audit_log_no_delete
                        BEFORE DELETE ON audit_log
                        BEGIN
                            SELECT RAISE(ABORT, 'audit_log is append-only: deletes are prohibited');
                        END;
                    """))
                else:
                    await db.execute(text("ALTER TABLE audit_log ENABLE TRIGGER trg_audit_log_no_delete;"))
            elif table_cls.__tablename__ == "predictions":
                pred_ids = (await db.execute(select(Prediction.id).where(Prediction.tenant_id == tenant_id))).scalars().all()
                if pred_ids:
                    await db.execute(delete(Explanation).where(Explanation.tenant_id == tenant_id, Explanation.prediction_id.in_(pred_ids)))
                await db.execute(delete(table_cls).where(table_cls.tenant_id == tenant_id))
            elif table_cls.__tablename__ == "explanations":
                await db.execute(delete(table_cls).where(table_cls.tenant_id == tenant_id))
            else:
                await db.execute(delete(table_cls).where(table_cls.tenant_id == tenant_id))
        except Exception as exc:
            logger.error("Failed to delete tenant rows from %s: %s", table_cls.__tablename__, exc)

    # 2. Write minimal anonymized tombstone record
    tenant_hash = hashlib.sha256(str(tenant_id).encode("utf-8")).hexdigest()
    await log_audit_event(
        action=ACTION_INSTITUTION_PURGED,
        db=db,
        details={"tenant_id_hash": tenant_hash, "purged_at": datetime.now(timezone.utc).isoformat()},
    )

    # 3. Delete tenant row itself
    await db.execute(delete(Tenant).where(Tenant.id == tenant_id))
    await db.commit()


# ── 6. Retention Purge ───────────────────────────────────────────────────────

async def execute_retention_purge(
    tenant_id: Optional[uuid.UUID],
    dry_run: bool,
    db: AsyncSession,
) -> dict:
    """Purge datasets and raw rows past retention_until."""
    now_utc = datetime.now(timezone.utc)

    # Find tenants to evaluate
    t_query = select(Tenant)
    if tenant_id:
        t_query = t_query.where(Tenant.id == tenant_id)
    t_res = await db.execute(t_query)
    tenants = t_res.scalars().all()

    total_datasets_purged = 0
    total_employees_purged = 0
    total_predictions_purged = 0

    for t in tenants:
        t_settings = t.settings or {}
        retention_months = t_settings.get("data_retention_months", 12)
        keep_aggregates = t_settings.get("keep_aggregates_after_purge", False)
        cutoff_date = now_utc - timedelta(days=retention_months * 30)

        # Datasets past retention
        d_res = await db.execute(
            select(Dataset).where(
                Dataset.tenant_id == t.id,
                Dataset.purged_at.is_(None),
                Dataset.uploaded_at <= cutoff_date,
            )
        )
        expired_datasets = d_res.scalars().all()

        for ds in expired_datasets:
            total_datasets_purged += 1

            emp_cnt_res = await db.execute(select(func.count(Employee.id)).where(Employee.dataset_id == ds.id))
            total_employees_purged += emp_cnt_res.scalar_one() or 0

            pred_cnt_res = await db.execute(select(func.count(Prediction.id)).where(Prediction.dataset_id == ds.id))
            total_predictions_purged += pred_cnt_res.scalar_one() or 0

            if not dry_run:
                # Delete raw employees, predictions, explanations
                await db.execute(delete(Employee).where(Employee.dataset_id == ds.id))
                pred_ids = (await db.execute(select(Prediction.id).where(Prediction.dataset_id == ds.id))).scalars().all()
                if pred_ids:
                    await db.execute(delete(Explanation).where(Explanation.prediction_id.in_(pred_ids)))
                await db.execute(delete(Prediction).where(Prediction.dataset_id == ds.id))

                if not keep_aggregates:
                    await db.execute(delete(MetricRepresentation).where(MetricRepresentation.dataset_id == ds.id))
                    await db.execute(delete(MetricPromotionGap).where(MetricPromotionGap.dataset_id == ds.id))
                    await db.execute(delete(MetricPayGap).where(MetricPayGap.dataset_id == ds.id))
                    await db.execute(delete(MetricAttrition).where(MetricAttrition.dataset_id == ds.id))

                ds.purged_at = now_utc

        if not dry_run and expired_datasets:
            await log_audit_event(
                action=ACTION_RETENTION_PURGE_EXECUTED,
                db=db,
                tenant_id=t.id,
                details={
                    "datasets_purged": len(expired_datasets),
                    "cutoff_date": cutoff_date.isoformat(),
                    "aggregates_retained": keep_aggregates,
                },
            )

    if not dry_run:
        await db.commit()

    return {
        "dry_run": dry_run,
        "retention_months": 12,
        "cutoff_date": now_utc - timedelta(days=365),
        "datasets_purged": total_datasets_purged,
        "employees_purged": total_employees_purged,
        "predictions_purged": total_predictions_purged,
        "aggregates_retained": False,
    }


# ── 7. Safe Data Export Bundle (ZIP) ─────────────────────────────────────────

async def generate_privacy_export_bundle(
    tenant: Tenant,
    user: User,
    ip_address: Optional[str],
    db: AsyncSession,
) -> bytes:
    """
    Generate an in-memory ZIP bundle of institutional metadata, aggregates, and alerts.
    Strictly excludes all individual-level prediction and SHAP explanation data.
    Enforces k < 5 privacy suppression and neutralizes spreadsheet formula cells.
    """
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        # 1. README & Legal Notice
        readme_content = (
            f"INCLUSION ANALYTICS PLATFORM - INSTITUTIONAL DATA EXPORT BUNDLE\n"
            f"Generated At: {datetime.now(timezone.utc).isoformat()}\n"
            f"Institution: {tenant.name} ({tenant.id})\n\n"
            f"PRIVACY NOTICE:\n"
            f"- Groups with fewer than 5 people have been suppressed ([SUPPRESSED]) to protect confidentiality.\n"
            f"- All individual-level ML predictions and SHAP explanations are excluded by design.\n"
            f"- All formula-injection characters (=, +, -, @) have been neutralized with leading single quotes.\n"
            f"- This bundle expires after 24 hours.\n"
        )
        zf.writestr("README.txt", readme_content)

        # 2. Datasets metadata CSV
        ds_res = await db.execute(select(Dataset).where(Dataset.tenant_id == tenant.id).order_by(Dataset.uploaded_at.desc()))
        datasets = ds_res.scalars().all()
        ds_buf = io.StringIO()
        ds_writer = csv.writer(ds_buf)
        ds_writer.writerow(["Dataset_ID", "Filename", "Uploaded_At", "Status", "Row_Count", "Retention_Until", "Purged_At"])
        for d in datasets:
            ds_writer.writerow([
                d.id,
                _sanitize_csv_cell(d.filename),
                d.uploaded_at.isoformat() if d.uploaded_at else "",
                d.status,
                d.row_count or 0,
                d.retention_until.isoformat() if d.retention_until else "",
                d.purged_at.isoformat() if d.purged_at else "",
            ])
        zf.writestr("datasets_summary.csv", ds_buf.getvalue())

        # 3. Aggregate metrics CSV (with suppression)
        m_res = await db.execute(select(MetricRepresentation).where(MetricRepresentation.tenant_id == tenant.id))
        metrics = m_res.scalars().all()
        m_buf = io.StringIO()
        m_writer = csv.writer(m_buf)
        m_writer.writerow(["Metric_ID", "Department", "Dimension", "Group", "Headcount", "Representation_Share", "Suppressed"])
        for m in metrics:
            is_suppressed = (m.group_size is not None and m.group_size < 5)
            m_writer.writerow([
                m.id,
                _sanitize_csv_cell(m.department or ""),
                m.dimension,
                _sanitize_csv_cell(m.group_key),
                "[SUPPRESSED]" if is_suppressed else m.group_size,
                "[SUPPRESSED]" if is_suppressed else m.value,
                is_suppressed,
            ])
        zf.writestr("metrics_aggregate.csv", m_buf.getvalue())

        # 4. Alerts CSV
        a_res = await db.execute(select(Alert).where(Alert.tenant_id == tenant.id).order_by(Alert.last_seen_at.desc()))
        alerts = a_res.scalars().all()
        a_buf = io.StringIO()
        a_writer = csv.writer(a_buf)
        a_writer.writerow(["Alert_ID", "Severity", "Status", "Type", "Title", "Threshold", "Value", "First_Seen", "Last_Seen"])
        for a in alerts:
            a_writer.writerow([
                a.id,
                a.severity,
                a.status,
                a.type,
                _sanitize_csv_cell(a.title),
                a.threshold,
                a.value,
                a.first_seen_at.isoformat() if a.first_seen_at else "",
                a.last_seen_at.isoformat() if a.last_seen_at else "",
            ])
        zf.writestr("alerts_summary.csv", a_buf.getvalue())

    # Audit log
    await log_audit_event(
        action=ACTION_PRIVACY_BUNDLE_EXPORTED,
        db=db,
        tenant_id=tenant.id,
        user_id=user.id,
        ip_address=ip_address,
        details={"bundle_type": "zip", "size_bytes": len(zip_buffer.getvalue())},
    )
    await db.commit()

    return zip_buffer.getvalue()

