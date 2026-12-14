"""
Dataset router — file upload, ingestion history, and status reporting.
"""
from __future__ import annotations

import logging
import math
from typing import Optional
import uuid

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import async_session
from app.dependencies import get_db
from app.middleware.rbac import require_admin
from app.models.dataset import Dataset
from app.models.dataset_source import DatasetSource
from app.models.user import User
from app.schemas.dataset import (
    DatasetListResponse,
    DatasetResponse,
    DatasetSourceProfileResponse,
)
from app.services.audit_service import (
    ACTION_DATASET_LIST,
    ACTION_DATASET_UPLOAD,
    ACTION_DATASET_VIEW,
    log_audit_event,
)
from app.services.ingestion_service import ingest_dataset
from app.services.metrics_service import recompute_metrics

from app.core.job_tracker import complete_job, register_job, start_job
from app.middleware.idempotency import (
    check_or_set_idempotency,
    save_idempotency_response,
)
from app.middleware.request_id import current_request_id

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/datasets", tags=["datasets"])


async def _background_recompute(
    tenant_id: uuid.UUID, dataset_id: uuid.UUID, parent_request_id: Optional[str] = None
) -> None:
    """Async background task that spins up its own DB session to recompute metrics and run batch ML predictions."""
    # Propagate parent correlation ID into background task context
    if parent_request_id:
        current_request_id.set(parent_request_id)

    job_id = await register_job(
        job_type="DATASET_METRICS_RECOMPUTE",
        tenant_id=tenant_id,
        dataset_id=dataset_id,
    )
    await start_job(job_id)

    try:
        async with async_session() as session:
            # Check dataset provenance before running ML
            d_stmt = select(Dataset).where(Dataset.id == dataset_id)
            d_row = (await session.execute(d_stmt)).scalar_one_or_none()

            await recompute_metrics(tenant_id=tenant_id, dataset_id=dataset_id, db=session)
            await session.commit()

            # Batch ML predictions after dataset metrics recompute (disabled for public surveys)
            if d_row and d_row.data_provenance == "public_survey":
                logger.info(
                    "Dataset %s provenance is 'public_survey'; batch ML predictions skipped per capability gating.",
                    dataset_id,
                )
            else:
                try:
                    from app.services.ml_service import run_batch_predictions
                    await run_batch_predictions(
                        tenant_id=tenant_id,
                        dataset_id=dataset_id,
                        model_version=settings.ml_model_version,
                        db=session,
                    )
                except Exception as ml_exc:
                    logger.error(
                        "Background ML prediction failed for tenant %s, dataset %s: %s",
                        tenant_id,
                        dataset_id,
                        ml_exc,
                    )

            # Alert Engine evaluation after metrics and predictions
            try:
                from app.services.alert_service import generate_alerts
                await generate_alerts(
                    tenant_id=tenant_id,
                    dataset_id=dataset_id,
                    db=session,
                )
            except Exception as alert_exc:
                logger.error(
                    "Background alert evaluation failed for tenant %s, dataset %s: %s",
                    tenant_id,
                    dataset_id,
                    alert_exc,
                )

        await complete_job(job_id, success=True)
    except Exception as exc:
        logger.error(
            "Background recomputation failed for tenant %s, dataset %s: %s",
            tenant_id,
            dataset_id,
            exc,
        )
        await complete_job(job_id, success=False, error=str(exc))


def _get_client_ip(request: Request) -> Optional[str]:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


@router.post(
    "/upload",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and ingest an HR dataset (.csv or .xlsx)",
)
async def upload_dataset(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """
    Upload and ingest an HR dataset (.csv or .xlsx).
    Restricted to users with 'admin' role. Supports Idempotency-Key header.
    """
    client_ip = _get_client_ip(request)
    idempotency_key = request.headers.get("Idempotency-Key")

    # 1. Idempotency Check
    if idempotency_key:
        is_new, record = await check_or_set_idempotency(idempotency_key, str(admin_user.tenant_id))
        if not is_new and record:
            if record["status"] == "processing":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "code": "REQUEST_IN_PROGRESS",
                        "message": "An upload operation with this Idempotency-Key is currently processing.",
                    },
                )
            if record["status"] == "completed" and record.get("response_body"):
                from fastapi.responses import Response as FastApiResponse
                return FastApiResponse(
                    content=record["response_body"],
                    status_code=record.get("response_status", 201),
                    media_type="application/json",
                    headers={"X-Cache-Lookup": "HIT", "X-Idempotent-Replay": "true"},
                )

    # 2. Enforce pre-upload compliance consent requirement
    from app.services.privacy_service import check_user_consent
    consent_status = await check_user_consent(admin_user.tenant_id, admin_user.id, db)
    if not consent_status["has_consented"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "CONSENT_REQUIRED",
                "message": "Pre-upload compliance consent must be accepted prior to uploading institutional data.",
            },
        )

    dataset = await ingest_dataset(
        file_input=file,
        filename=file.filename or "upload.csv",
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        db=db,
    )

    await log_audit_event(
        action=ACTION_DATASET_UPLOAD,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"datasets/{dataset.id}",
        ip_address=client_ip,
    )

    # Trigger background metrics recomputation if upload succeeded
    req_id = getattr(request.state, "request_id", None)
    if dataset.status == "completed":
        background_tasks.add_task(
            _background_recompute,
            tenant_id=admin_user.tenant_id,
            dataset_id=dataset.id,
            parent_request_id=req_id,
        )

    response_data = DatasetResponse.model_validate(dataset)
    if idempotency_key:
        await save_idempotency_response(
            idempotency_key,
            str(admin_user.tenant_id),
            201,
            response_data.model_dump_json(),
            {"content-type": "application/json"},
        )

    return response_data


@router.get(
    "",
    response_model=DatasetListResponse,
    summary="List upload history for caller's tenant (paginated)",
)
async def list_datasets(
    request: Request,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> DatasetListResponse:
    """
    List historical dataset uploads strictly scoped to the caller's tenant.
    """
    client_ip = _get_client_ip(request)

    # 1. Total count
    count_stmt = (
        select(func.count())
        .select_from(Dataset)
        .where(Dataset.tenant_id == admin_user.tenant_id)
    )
    total = (await db.execute(count_stmt)).scalar() or 0

    # 2. Paginated rows
    offset = (page - 1) * page_size
    query_stmt = (
        select(Dataset)
        .where(Dataset.tenant_id == admin_user.tenant_id)
        .order_by(Dataset.uploaded_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    rows = (await db.execute(query_stmt)).scalars().all()

    pages = math.ceil(total / page_size) if total > 0 else 1

    await log_audit_event(
        action=ACTION_DATASET_LIST,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        ip_address=client_ip,
    )

    return DatasetListResponse(
        items=[DatasetResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Get status and error report for a specific dataset",
)
async def get_dataset(
    dataset_id: uuid.UUID,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> DatasetResponse:
    """
    Retrieve dataset status and validation error report.
    Enforces strict tenant isolation (returns 404 if dataset belongs to another tenant).
    """
    client_ip = _get_client_ip(request)

    stmt = select(Dataset).where(
        Dataset.id == dataset_id,
        Dataset.tenant_id == admin_user.tenant_id,
    )
    dataset = (await db.execute(stmt)).scalar_one_or_none()

    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found.",
        )

    await log_audit_event(
        action=ACTION_DATASET_VIEW,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"datasets/{dataset.id}",
        ip_address=client_ip,
    )

    return DatasetResponse.model_validate(dataset)


@router.get(
    "/{dataset_id}/source-profile",
    response_model=DatasetSourceProfileResponse,
    summary="Get data provenance, licence, capabilities, and label vocabulary for a dataset",
)
async def get_dataset_source_profile(
    dataset_id: uuid.UUID,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> DatasetSourceProfileResponse:
    """
    Retrieve external provenance profile, legal licence, and feature capability flags.
    Enforces tenant scoping (returns 404 if dataset is not found in tenant).
    """
    stmt = (
        select(DatasetSource)
        .where(
            DatasetSource.dataset_id == dataset_id,
            DatasetSource.tenant_id == admin_user.tenant_id,
        )
    )
    source = (await db.execute(stmt)).scalar_one_or_none()

    if source is None:
        # Check if dataset itself exists
        d_stmt = select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.tenant_id == admin_user.tenant_id,
        )
        dataset = (await db.execute(d_stmt)).scalar_one_or_none()
        if dataset is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset '{dataset_id}' not found.",
            )
        # Internal dataset has default internal provenance
        return DatasetSourceProfileResponse(
            dataset_id=dataset.id,
            data_provenance=dataset.data_provenance,
            source_name="Tenant Internal Personnel Upload",
            source_version="Current",
            licence="Proprietary / Institutional Internal Use Only",
            licence_url=None,
            attribution_text=f"Uploaded by authorized administrator within tenant {admin_user.tenant_id}.",
            retrieved_at=dataset.uploaded_at,
            checksum_sha256="N/A",
            raw_row_count=dataset.row_count or 0,
            cleaned_row_count=dataset.row_count or 0,
            cleaning_metadata={},
            capabilities={
                "can_calculate_pay_gap": True,
                "can_calculate_representation": True,
                "can_calculate_promotion": True,
                "can_calculate_attrition": True,
                "can_run_ml": True,
            },
            label_vocabulary={},
            notes="Institutional internal snapshot with full longitudinal metrics and ML risk scoring enabled.",
        )

    return DatasetSourceProfileResponse(
        dataset_id=source.dataset_id,
        data_provenance="public_survey",
        source_name=source.source_name,
        source_version=source.source_version,
        licence=source.licence,
        licence_url="https://opendatacommons.org/licenses/odbl/1-0/",
        attribution_text=source.attribution_text,
        retrieved_at=source.retrieved_at,
        checksum_sha256=source.checksum_sha256,
        raw_row_count=source.raw_row_count,
        cleaned_row_count=source.cleaned_row_count,
        cleaning_metadata=source.cleaning_metadata,
        capabilities=source.capabilities,
        label_vocabulary=source.label_vocabulary,
        notes="Cross-sectional public survey data does not track employee velocity. Promotion and attrition metrics and ML scoring are disabled.",
    )


