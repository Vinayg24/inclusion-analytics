"""
Metrics router — trigger manual recomputation, trend lines, heatmaps,
workforce composition, and actionable insights.
"""
from __future__ import annotations

import hashlib
import logging
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.cache import get_metrics_cache, invalidate_tenant_cache, set_metrics_cache
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.middleware.rbac import require_admin
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.metric import (
    CompositionResponse,
    HeatmapResponse,
    InsightsResponse,
    MetricCountSummary,
    MetricsSummaryResponse,
    PayGapDecompositionResponse,
    RecomputeMetricsRequest,
    RecomputeMetricsResponse,
    TrendResponse,
)
from app.services.audit_service import log_audit_event
from app.services.metrics_query_service import (
    get_metrics_composition,
    get_metrics_heatmap,
    get_metrics_insights,
    get_metrics_summary,
    get_metrics_trend,
)
from app.services.metrics_service import recompute_metrics

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/metrics", tags=["metrics"])

# Audit Action Constants
ACTION_METRICS_RECOMPUTE: str = "METRICS_RECOMPUTE"
ACTION_METRICS_TREND: str = "METRICS_TREND"
ACTION_METRICS_HEATMAP: str = "METRICS_HEATMAP"
ACTION_METRICS_COMPOSITION: str = "METRICS_COMPOSITION"
ACTION_METRICS_INSIGHTS: str = "METRICS_INSIGHTS"
ACTION_METRICS_SUMMARY: str = "METRICS_SUMMARY"
ACTION_PAY_GAP_DECOMPOSITION: str = "PAY_GAP_DECOMPOSITION_VIEWED"


def _can_user_access_pay_gap(user: User) -> bool:
    """Evaluate whether the user is authorized to inspect pay-gap metrics."""
    if user.role_obj and user.role_obj.name == "admin":
        return True
    settings = get_settings()
    if settings.viewer_can_see_pay_gap:
        return True
    permissions = user.role_obj.permissions if user.role_obj else {}
    return bool(permissions.get("can_view_pay_gap", False))


async def _assert_metric_allowed_for_dataset(
    metric_name: str,
    tenant_id: uuid.UUID,
    db: AsyncSession,
) -> None:
    if metric_name in ("promotion_gap", "attrition"):
        stmt = select(Dataset).where(Dataset.tenant_id == tenant_id).order_by(Dataset.uploaded_at.desc())
        dataset = (await db.execute(stmt)).scalars().first()
        if dataset and dataset.data_provenance == "public_survey":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Metric '{metric_name.replace('_', '-')}' is not supported for public survey benchmark datasets (cross-sectional data lacks longitudinal events; can_calculate_{metric_name}=False).",
            )


@router.post(
    "/recompute",
    response_model=RecomputeMetricsResponse,
    status_code=status.HTTP_200_OK,
    summary="Manually trigger metrics recomputation for a dataset",
)
async def trigger_recompute_metrics(
    payload: RecomputeMetricsRequest,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> RecomputeMetricsResponse:
    """
    Manually recomputes all four core inclusion metrics for the given dataset.
    Restricted to admin role; strictly scoped to the caller's tenant.
    Invalidates cached metrics upon completion.
    """
    stmt = select(Dataset).where(
        Dataset.id == payload.dataset_id,
        Dataset.tenant_id == admin_user.tenant_id,
    )
    dataset = (await db.execute(stmt)).scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found or does not belong to your institution",
        )

    summary = await recompute_metrics(
        tenant_id=admin_user.tenant_id,
        dataset_id=payload.dataset_id,
        db=db,
        include_intersectional=payload.include_intersectional,
    )

    # Batch ML predictions after metrics recompute
    try:
        from app.services.ml_service import run_batch_predictions
        await run_batch_predictions(
            tenant_id=admin_user.tenant_id,
            dataset_id=payload.dataset_id,
            model_version=settings.ml_model_version,
            db=db,
        )
    except Exception as ml_exc:
        logger.error("ML batch predictions error following metrics recompute: %s", ml_exc)

    await db.commit()

    # Invalidate cached query results for this tenant
    await invalidate_tenant_cache(admin_user.tenant_id)

    # Log audit event
    await log_audit_event(
        action=ACTION_METRICS_RECOMPUTE,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"datasets/{payload.dataset_id}/metrics",
    )

    return RecomputeMetricsResponse(
        status="completed",
        tenant_id=admin_user.tenant_id,
        dataset_id=payload.dataset_id,
        results=MetricCountSummary(**summary),
    )


@router.get(
    "/summary",
    response_model=MetricsSummaryResponse,
    summary="Institutional inclusion KPI metrics and top insight summary",
)
async def get_summary_endpoint(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MetricsSummaryResponse:
    """
    Returns executive-level inclusion metrics, headcount, suppressed group count,
    unresolved gaps count, and primary actionable insight.
    Sensitive pay gap data is masked for viewers without permission.
    """
    can_view_pay = _can_user_access_pay_gap(current_user)
    cache_key = f"metrics:{current_user.tenant_id}:summary:pay={can_view_pay}"
    cached = await get_metrics_cache(cache_key)
    if cached:
        return MetricsSummaryResponse(**cached)

    result = await get_metrics_summary(
        tenant_id=current_user.tenant_id,
        can_view_pay=can_view_pay,
        db=db,
    )

    await set_metrics_cache(cache_key, result.model_dump(mode="json"))

    await log_audit_event(
        action=ACTION_METRICS_SUMMARY,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource="metrics/summary",
    )

    return result


@router.get(
    "/trend",
    response_model=TrendResponse,
    summary="Historical metric trend points across dataset snapshots",
)
async def get_trend_endpoint(
    metric: str = Query(..., description="representation, promotion-gap, pay-gap, attrition"),
    dimension: Optional[str] = Query(None, description="gender, ethnicity, or intersectional"),
    department: Optional[str] = Query(None, description="Department name, or None for institutional"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrendResponse:
    """
    Returns one point per completed dataset snapshot, oldest to newest.
    Suppressed points have value=null.
    """
    norm_metric = metric.strip().lower().replace("-", "_")
    valid_metrics = {"representation", "promotion_gap", "pay_gap", "attrition"}
    if norm_metric not in valid_metrics:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid metric '{metric}'. Must be one of: representation, promotion-gap, pay-gap, attrition",
        )

    await _assert_metric_allowed_for_dataset(norm_metric, current_user.tenant_id, db)

    # RBAC: Check pay gap access
    if norm_metric == "pay_gap" and not _can_user_access_pay_gap(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pay gap metrics are restricted to administrators.",
        )

    # Cache lookup
    cache_key = (
        f"metrics:{current_user.tenant_id}:trend:{norm_metric}:"
        f"{dimension or 'all'}:{department or 'all'}"
    )
    cached = await get_metrics_cache(cache_key)
    if cached:
        return TrendResponse(**cached)

    result = await get_metrics_trend(
        tenant_id=current_user.tenant_id,
        metric=norm_metric,
        dimension=dimension,
        department=department,
        db=db,
    )

    await set_metrics_cache(cache_key, result.model_dump(mode="json"))

    await log_audit_event(
        action=ACTION_METRICS_TREND,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"metrics/trend?metric={norm_metric}",
    )

    return result


@router.get(
    "/heatmap",
    response_model=HeatmapResponse,
    summary="2D Department x Group disparity heatmap matrix",
)
async def get_heatmap_endpoint(
    metric: str = Query(..., description="attrition, promotion-gap, representation"),
    dimension: str = Query("gender", description="gender or ethnicity"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> HeatmapResponse:
    """
    Matrix of department x group for latest dataset.
    Suppressed cells have null values and no size.
    """
    norm_metric = metric.strip().lower().replace("-", "_")
    valid_metrics = {"attrition", "promotion_gap", "representation", "pay_gap"}
    if norm_metric not in valid_metrics:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid metric '{metric}'. Must be one of: attrition, promotion-gap, representation",
        )

    await _assert_metric_allowed_for_dataset(norm_metric, current_user.tenant_id, db)

    if norm_metric == "pay_gap" and not _can_user_access_pay_gap(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Pay gap metrics are restricted to administrators.",
        )

    cache_key = f"metrics:{current_user.tenant_id}:heatmap:{norm_metric}:{dimension}"
    cached = await get_metrics_cache(cache_key)
    if cached:
        return HeatmapResponse(**cached)

    result = await get_metrics_heatmap(
        tenant_id=current_user.tenant_id,
        metric=norm_metric,
        dimension=dimension,
        db=db,
    )

    await set_metrics_cache(cache_key, result.model_dump(mode="json"))

    await log_audit_event(
        action=ACTION_METRICS_HEATMAP,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"metrics/heatmap?metric={norm_metric}&dimension={dimension}",
    )

    return result


@router.get(
    "/composition",
    response_model=CompositionResponse,
    summary="Workforce demographic composition with complementary suppression",
)
async def get_composition_endpoint(
    dimension: str = Query("gender", description="gender or ethnicity"),
    department: Optional[str] = Query(None, description="Optional department to compare"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CompositionResponse:
    """
    Share of each demographic group in institution vs selected department.
    Small groups follow primary and complementary privacy suppression.
    """
    if dimension not in ("gender", "ethnicity"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Dimension must be 'gender' or 'ethnicity'",
        )

    cache_key = f"metrics:{current_user.tenant_id}:composition:{dimension}:{department or 'all'}"
    cached = await get_metrics_cache(cache_key)
    if cached:
        return CompositionResponse(**cached)

    result = await get_metrics_composition(
        tenant_id=current_user.tenant_id,
        dimension=dimension,
        department=department,
        db=db,
    )

    await set_metrics_cache(cache_key, result.model_dump(mode="json"))

    await log_audit_event(
        action=ACTION_METRICS_COMPOSITION,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"metrics/composition?dimension={dimension}",
    )

    return result


@router.get(
    "/insights",
    response_model=InsightsResponse,
    summary="Plain-language statistical insights derived by transparent threshold rules",
)
async def get_insights_endpoint(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InsightsResponse:
    """
    Returns 3-5 plain-language insight strings generated from the data by simple,
    transparent rules (no ML, no LLM).
    An insight never references a suppressed group or reveals a small count.
    """
    can_view_pay = _can_user_access_pay_gap(current_user)
    cache_key = f"metrics:{current_user.tenant_id}:insights:pay={can_view_pay}"
    cached = await get_metrics_cache(cache_key)
    if cached:
        return InsightsResponse(**cached)

    result = await get_metrics_insights(
        tenant_id=current_user.tenant_id,
        can_view_pay=can_view_pay,
        db=db,
    )

    await set_metrics_cache(cache_key, result.model_dump(mode="json"))

    await log_audit_event(
        action=ACTION_METRICS_INSIGHTS,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource="metrics/insights",
    )

    return result


@router.get(
    "/pay-gap/decomposition",
    response_model=PayGapDecompositionResponse,
    summary="Twofold Oaxaca-Blinder pay gap decomposition with bootstrap confidence intervals",
)
async def get_pay_gap_decomposition_endpoint(
    group: str = Query(..., description="Focal demographic group key (e.g. 'Female')"),
    reference: Optional[str] = Query(None, description="Reference demographic group key (e.g. 'Male')"),
    dimension: str = Query("gender", description="Demographic dimension ('gender' or 'ethnicity')"),
    dataset_id: Optional[uuid.UUID] = Query(None, description="Dataset snapshot UUID"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PayGapDecompositionResponse:
    """
    Oaxaca-Blinder decomposition separating pay disparity into observable endowments
    (role, seniority, experience) and unexplained residuals with bootstrap 95% CIs.
    """
    if not _can_user_access_pay_gap(current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view pay-gap decomposition.",
        )

    if dimension not in ("gender", "ethnicity"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Dimension must be 'gender' or 'ethnicity'",
        )

    # 1. Resolve dataset
    if dataset_id:
        ds_stmt = select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.tenant_id == current_user.tenant_id,
        )
    else:
        ds_stmt = (
            select(Dataset)
            .where(
                Dataset.tenant_id == current_user.tenant_id,
                Dataset.status.in_(["completed", "ready"]),
            )
            .order_by(Dataset.uploaded_at.desc())
            .limit(1)
        )
    dataset = (await db.execute(ds_stmt)).scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found or no completed dataset available.",
        )

    # 2. Capability gating
    from app.models.dataset_source import DatasetSource
    source_stmt = select(DatasetSource).where(DatasetSource.dataset_id == dataset.id)
    dataset_source = (await db.execute(source_stmt)).scalar_one_or_none()
    if dataset_source:
        caps = dataset_source.capabilities or {}
        if not caps.get("can_calculate_decomposition", True) or not caps.get("can_calculate_pay_gap", True):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Dataset capabilities do not permit econometric pay gap decomposition.",
            )

    # 3. Check Cache
    ref_key = reference or "auto"
    cache_key = f"metrics:{current_user.tenant_id}:decomp:{dataset.id}:{dimension}:{group}:{ref_key}:{current_user.role_id}"
    cached = await get_metrics_cache(cache_key)
    if cached:
        return PayGapDecompositionResponse(**cached)

    # 4. Fetch Employees
    from app.models.employee import Employee
    emp_stmt = select(Employee).where(
        Employee.tenant_id == current_user.tenant_id,
        Employee.dataset_id == dataset.id,
    )
    employees = (await db.execute(emp_stmt)).scalars().all()
    if not employees:
        raise HTTPException(status_code=404, detail="No employee records found in dataset.")

    import pandas as pd
    rows = [
        {
            "department": e.department,
            "gender": e.gender,
            "ethnicity": e.ethnicity,
            "tenure": e.tenure,
            "job_level": e.job_level,
            "salary": e.salary,
        }
        for e in employees
    ]
    df = pd.DataFrame(rows)

    dim_col = "gender" if dimension == "gender" else "ethnicity"
    if dim_col not in df.columns or df[dim_col].dropna().empty:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Dimension '{dimension}' has no valid values in this dataset.",
        )

    # If reference not supplied, auto-pick largest group distinct from focal group
    if not reference:
        counts = df[dim_col].value_counts()
        other_groups = [g for g in counts.index if g != group]
        if not other_groups:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot perform decomposition: only one demographic group exists in dataset.",
            )
        reference = str(other_groups[0])

    focal_filter = df[dim_col] == group
    ref_filter = df[dim_col] == reference

    from app.services.decomposition_service import (
        compute_decomposition,
        InsufficientDataError,
        ProtectedAttributeViolationError,
    )

    try:
        decomp_result = compute_decomposition(
            employees_df=df,
            focal_filter=focal_filter,
            ref_filter=ref_filter,
        )
    except ProtectedAttributeViolationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except InsufficientDataError as e:
        decomp_result = {
            "status": "insufficient_data",
            "message": str(e),
            "sample_sizes": {"focal_count": int(focal_filter.sum()), "reference_count": int(ref_filter.sum())},
            "limitation_disclaimer": "Unexplained does not mean discrimination. It can reflect factors not measured here.",
        }

    decomp_result["dataset_id"] = dataset.id
    decomp_result["dimension"] = dimension
    decomp_result["focal_group"] = group
    decomp_result["reference_group"] = reference

    response_obj = PayGapDecompositionResponse(**decomp_result)

    await set_metrics_cache(cache_key, response_obj.model_dump(mode="json"))

    await log_audit_event(
        action=ACTION_PAY_GAP_DECOMPOSITION,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        resource=f"metrics/pay-gap/decomposition?dimension={dimension}&group={group}&reference={reference}",
    )

    return response_obj

