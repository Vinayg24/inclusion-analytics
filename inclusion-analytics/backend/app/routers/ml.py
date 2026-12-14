"""
Machine Learning and Explainability API router.
Enforces multi-tenant scoping, RBAC matrices, audit logging on EVERY access,
rate-limiting against scrapers, and statistical privacy suppression.
"""
from __future__ import annotations

import logging
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.limiter import limiter
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.middleware.rbac import require_admin
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.ml import (
    GlobalImportanceResponse,
    LocalExplanationResponse,
    ModelInfoResponse,
    PredictionListResponse,
    RescoreRequest,
    RescoreResponse,
    RiskSummaryResponse,
)
from app.services.audit_service import log_audit_event
from app.services.ml_client import ml_client
from app.services.ml_service import (
    ACTION_ML_EXPLANATION,
    ACTION_ML_GLOBAL_IMPORTANCE,
    ACTION_ML_MODEL_INFO,
    ACTION_ML_PREDICTIONS_LIST,
    ACTION_ML_RESCORE,
    ACTION_ML_RISK_SUMMARY,
    get_employee_explanation,
    get_predictions_paginated,
    get_risk_summary,
    run_batch_predictions,
)


logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/ml", tags=["ml"])


async def _assert_ml_allowed_for_dataset(
    dataset_id: Optional[uuid.UUID],
    tenant_id: uuid.UUID,
    db: AsyncSession,
) -> None:
    stmt = select(Dataset).where(Dataset.tenant_id == tenant_id)
    if dataset_id:
        stmt = stmt.where(Dataset.id == dataset_id)
    else:
        stmt = stmt.order_by(Dataset.uploaded_at.desc())
    dataset = (await db.execute(stmt)).scalars().first()
    if dataset and dataset.data_provenance == "public_survey":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="ML predictive scoring is disabled for public survey benchmark datasets (can_run_ml=False).",
        )


@router.get(
    "/model-info",
    response_model=ModelInfoResponse,
    summary="Model metadata, performance metrics, and intended-use disclaimers",
)
async def get_model_info_endpoint(
    model_version: Optional[str] = Query(None, description="Model version (e.g. '1.0.0')"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ModelInfoResponse:
    """
    Returns platform model specifications, CV performance metrics, decision thresholds,
    and mandatory intended-use legal/ethical disclaimers.
    Accessible to Admin and Viewer roles.
    """
    info = await ml_client.get_model_info(model_version)

    await log_audit_event(
        action=ACTION_ML_MODEL_INFO,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"ml/model-info?version={info['version']}",
    )

    return ModelInfoResponse(**info)


@router.get(
    "/importance/global",
    response_model=GlobalImportanceResponse,
    summary="Aggregate global feature importance across validation cohorts",
)
async def get_global_importance_endpoint(
    model_version: Optional[str] = Query(None, description="Model version"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GlobalImportanceResponse:
    """
    Returns macro-level mean absolute SHAP values for features across institutional data.
    Aggregated population summary; safe for Viewer inspection.
    """
    imp = await ml_client.get_global_importance(model_version)

    await log_audit_event(
        action=ACTION_ML_GLOBAL_IMPORTANCE,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"ml/importance/global?version={imp.get('model_version')}",
    )

    return GlobalImportanceResponse(**imp)


@router.get(
    "/risk-summary",
    response_model=RiskSummaryResponse,
    summary="Departmental risk band counts with small-cell privacy suppression",
)
async def get_risk_summary_endpoint(
    dataset_id: Optional[uuid.UUID] = Query(None, description="Optional dataset UUID"),
    model_version: str = Query("1.0.0", description="Model version"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RiskSummaryResponse:
    """
    Returns employee counts per risk band (Low, Medium, High) grouped by department.
    Enforces privacy suppression: departments with < 5 employees have counts masked,
    and complementary secondary suppression is applied to prevent subtraction leakage.
    Accessible to Admin and Viewer roles.
    """
    await _assert_ml_allowed_for_dataset(dataset_id, current_user.tenant_id, db)
    summary = await get_risk_summary(
        tenant_id=current_user.tenant_id,
        dataset_id=dataset_id,
        model_version=model_version,
        db=db,
    )

    await log_audit_event(
        action=ACTION_ML_RISK_SUMMARY,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"ml/risk-summary?dataset_id={summary.dataset_id}",
    )

    return summary


@router.get(
    "/predictions",
    response_model=PredictionListResponse,
    summary="Paginated employee risk predictions (Admin Only)",
)
async def get_predictions_endpoint(
    dataset_id: Optional[uuid.UUID] = Query(None, description="Optional dataset UUID"),
    department: Optional[str] = Query(None, description="Filter by department"),
    risk_band: Optional[str] = Query(None, description="Filter by risk band (Low, Medium, High)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Page size (max 100)"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> PredictionListResponse:
    """
    Returns paginated list of pseudonymous employee references and categorical risk bands.
    Never exposes employee names or protected attributes.
    Restricted strictly to Administrator role (Viewers receive 403 Forbidden).
    """
    await _assert_ml_allowed_for_dataset(dataset_id, admin_user.tenant_id, db)
    result = await get_predictions_paginated(
        tenant_id=admin_user.tenant_id,
        dataset_id=dataset_id,
        department=department,
        risk_band=risk_band,
        page=page,
        page_size=page_size,
        db=db,
    )

    await log_audit_event(
        action=ACTION_ML_PREDICTIONS_LIST,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"ml/predictions?dataset_id={result.dataset_id}&page={page}",
    )

    return result


@router.get(
    "/explain/{employee_ref}",
    response_model=LocalExplanationResponse,
    summary="Auditable local SHAP explanation for an employee record (Admin Only)",
)
@limiter.limit("30/minute")
async def get_explain_endpoint(
    request: Request,
    employee_ref: str,
    dataset_id: Optional[uuid.UUID] = Query(None, description="Optional dataset UUID"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> LocalExplanationResponse:
    """
    Returns full individual-level explanation: confidence score, discrete risk band,
    additive SHAP waterfall breakdown, top risk factors, and non-causal plain-language text.
    
    Security & Privacy Rules:
    - Restricted to Administrator role (Viewers receive 403 Forbidden).
    - Rate limited to 30 requests/minute to prevent bulk employee scraping.
    - Tenant-isolated: returns 404 Not Found if employee_ref belongs to another tenant.
    - Emits an immutable audit log entry recording the exact employee_ref accessed.
    """
    await _assert_ml_allowed_for_dataset(dataset_id, admin_user.tenant_id, db)
    explanation = await get_employee_explanation(
        tenant_id=admin_user.tenant_id,
        employee_ref=employee_ref,
        dataset_id=dataset_id,
        db=db,
    )

    await log_audit_event(
        action=ACTION_ML_EXPLANATION,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"ml/explain/{employee_ref}",
    )

    return explanation


@router.post(
    "/rescore",
    response_model=RescoreResponse,
    summary="Manually trigger dataset prediction rescore (Admin Only)",
)
async def trigger_rescore_endpoint(
    payload: RescoreRequest,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> RescoreResponse:
    """
    Triggers an idempotent batch re-evaluation of all employee records in a dataset.
    Stores updated predictions and explanations atomically and invalidates related caches.
    Restricted to Administrator role.
    """
    # Reject rescoring on public survey benchmark datasets
    d_stmt = select(Dataset).where(
        Dataset.id == payload.dataset_id,
        Dataset.tenant_id == admin_user.tenant_id,
    )
    dataset = (await db.execute(d_stmt)).scalar_one_or_none()
    if dataset and dataset.data_provenance == "public_survey":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="ML predictive scoring is disabled for public survey benchmark datasets (can_run_ml=False).",
        )

    res = await run_batch_predictions(
        tenant_id=admin_user.tenant_id,
        dataset_id=payload.dataset_id,
        model_version=payload.model_version,
        db=db,
    )

    try:
        from app.services.alert_service import generate_alerts
        await generate_alerts(
            tenant_id=admin_user.tenant_id,
            dataset_id=payload.dataset_id,
            db=db,
            user_id=admin_user.id,
        )
    except Exception as a_exc:
        logger.warning("Alert evaluation after rescore failed: %s", a_exc)

    await log_audit_event(
        action=ACTION_ML_RESCORE,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"ml/rescore?dataset_id={payload.dataset_id}&version={payload.model_version}",
    )

    return RescoreResponse(
        status="completed",
        tenant_id=str(admin_user.tenant_id),
        dataset_id=str(payload.dataset_id),
        model_version=payload.model_version,
        predictions_count=res["predictions_count"],
        explanations_count=res["explanations_count"],
        duration_ms=res["duration_ms"],
        message="Dataset rescore completed successfully. Caches invalidated.",
    )

