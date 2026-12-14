"""
Machine Learning service layer: batch scoring, database persistence,
small-cell privacy suppression, paginated prediction filtering, and local explanations.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional, Tuple
import uuid

from fastapi import HTTPException, status
from sqlalchemy import case, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.core.cache import get_metrics_cache, set_metrics_cache, invalidate_tenant_cache
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.ml import Explanation, GlobalImportance, ModelRegistry, Prediction
from app.models.tenant import Tenant
from app.schemas.ml import (
    DepartmentRiskCounts,
    FactorItem,
    LocalExplanationResponse,
    PredictionItem,
    PredictionListResponse,
    RiskSummaryResponse,
    WaterfallItem,
)
from app.services.ml_client import ml_client

# Ensure repository root is on sys.path so 'ml' module is discoverable
import sys
from pathlib import Path
_repo_root = str(Path(__file__).resolve().parents[4])
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

from ml.src.contract import DISCLAIMER_TEXT


logger = logging.getLogger(__name__)
settings = get_settings()

ACTION_ML_MODEL_INFO: str = "ML_MODEL_INFO_VIEWED"
ACTION_ML_GLOBAL_IMPORTANCE: str = "ML_GLOBAL_IMPORTANCE_VIEWED"
ACTION_ML_RISK_SUMMARY: str = "ML_RISK_SUMMARY_VIEWED"
ACTION_ML_PREDICTIONS_LIST: str = "ML_PREDICTIONS_LIST_VIEWED"
ACTION_ML_EXPLANATION: str = "ML_EXPLANATION_VIEWED"
ACTION_ML_RESCORE: str = "ML_RESCORE"


async def get_target_dataset_id(
    tenant_id: uuid.UUID,
    dataset_id: Optional[uuid.UUID],
    db: AsyncSession,
) -> uuid.UUID:
    """Returns dataset_id or falls back to the tenant's latest completed dataset."""
    if dataset_id:
        stmt = select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.tenant_id == tenant_id,
        )
        ds = (await db.execute(stmt)).scalar_one_or_none()
        if not ds:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Dataset not found or does not belong to your institution",
            )
        return ds.id

    stmt = (
        select(Dataset.id)
        .where(Dataset.tenant_id == tenant_id, Dataset.status == "completed")
        .order_by(Dataset.uploaded_at.desc())
        .limit(1)
    )
    latest_id = (await db.execute(stmt)).scalar_one_or_none()
    if not latest_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No completed datasets available for analysis",
        )
    return latest_id


async def run_batch_predictions(
    tenant_id: uuid.UUID,
    dataset_id: uuid.UUID,
    model_version: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Idempotently computes predictions and explanations for all employees in a dataset.
    Stores records in `predictions` and `explanations` atomically.
    Invalidates related caches upon completion.
    """
    start_time = time.perf_counter()

    # 1. Fetch employee records for dataset
    emp_stmt = select(Employee).where(
        Employee.tenant_id == tenant_id,
        Employee.dataset_id == dataset_id,
    )
    employees = (await db.execute(emp_stmt)).scalars().all()
    if not employees:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No employee records found in dataset",
        )

    # 2. Delete existing predictions for this dataset + version (Idempotency)
    del_stmt = delete(Prediction).where(
        Prediction.tenant_id == tenant_id,
        Prediction.dataset_id == dataset_id,
        Prediction.model_version == model_version,
    )
    await db.execute(del_stmt)

    # 3. Prepare inference records (Protected attributes gender & ethnicity are strictly excluded)
    records = []
    for emp in employees:
        records.append({
            "employee_ref": emp.employee_id,
            "department": emp.department or "General",
            "job_level": emp.job_level or "Associate",
            "tenure": float(emp.tenure or 1.0),
            "salary": float(emp.salary or 65000.0),
            "promoted_flag": int(emp.promoted_flag or 0),
        })

    # 4. Run ML inference via ML client
    status_str, batch_result = await ml_client.predict_and_explain(
        records=records,
        model_version=model_version,
        top_n=6,
    )

    created_predictions: List[Prediction] = []
    created_explanations: List[Explanation] = []

    if status_str == "ok" and batch_result:
        pred_dict = {p.employee_ref: p for p in batch_result.predictions}
        for emp in employees:
            p_obj = pred_dict.get(emp.employee_id)
            score = p_obj.score if p_obj else 0.15
            risk_band = p_obj.risk_band if p_obj else "Low"

            pred_id = uuid.uuid4()
            prediction = Prediction(
                id=pred_id,
                tenant_id=tenant_id,
                dataset_id=dataset_id,
                employee_ref=emp.employee_id,
                model_name=ml_client.model_name,
                model_version=model_version,
                score=score,
                risk_band=risk_band,
            )
            created_predictions.append(prediction)

            if p_obj and p_obj.explanation:
                exp = p_obj.explanation
                explanation = Explanation(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    prediction_id=pred_id,
                    base_value=exp.base_value,
                    top_factors=[f.model_dump() for f in exp.top_factors],
                    waterfall=[w.model_dump() for w in exp.waterfall],
                )
                created_explanations.append(explanation)
    else:
        # Graceful fallback: model unavailable
        logger.warning("ML inference returned %s; storing fallback predictions.", status_str)
        for emp in employees:
            pred_id = uuid.uuid4()
            prediction = Prediction(
                id=pred_id,
                tenant_id=tenant_id,
                dataset_id=dataset_id,
                employee_ref=emp.employee_id,
                model_name=ml_client.model_name,
                model_version=model_version,
                score=0.10,
                risk_band="Low",
            )
            created_predictions.append(prediction)

    db.add_all(created_predictions)
    db.add_all(created_explanations)
    await db.commit()

    # Invalidate cache
    await invalidate_tenant_cache(tenant_id)

    duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
    logger.info(
        "Batch predictions complete for tenant %s dataset %s: %d predictions in %.2f ms",
        tenant_id, dataset_id, len(created_predictions), duration_ms
    )

    return {
        "predictions_count": len(created_predictions),
        "explanations_count": len(created_explanations),
        "duration_ms": duration_ms,
    }


async def get_risk_summary(
    tenant_id: uuid.UUID,
    dataset_id: Optional[uuid.UUID],
    model_version: str,
    db: AsyncSession,
) -> RiskSummaryResponse:
    """
    Computes department-level risk band distribution with statistical privacy protection:
    - Departments with < 5 employees are suppressed.
    - If exactly one department is suppressed, complementary secondary suppression is applied.
    """
    target_ds_id = await get_target_dataset_id(tenant_id, dataset_id, db)

    # Cache lookup
    cache_key = f"ml:{tenant_id}:{target_ds_id}:{model_version}:risk_summary"
    cached = await get_metrics_cache(cache_key)
    if cached:
        return RiskSummaryResponse(**cached)

    # Query predictions joined with employees
    stmt = (
        select(
            Employee.department,
            func.count(Prediction.id).label("total_count"),
            func.sum(case((Prediction.risk_band == "Low", 1), else_=0)).label("low_count"),
            func.sum(case((Prediction.risk_band == "Medium", 1), else_=0)).label("med_count"),
            func.sum(case((Prediction.risk_band == "High", 1), else_=0)).label("high_count"),
        )
        .select_from(Prediction)
        .join(
            Employee,
            (Employee.tenant_id == Prediction.tenant_id)
            & (Employee.dataset_id == Prediction.dataset_id)
            & (Employee.employee_id == Prediction.employee_ref),
        )
        .where(
            Prediction.tenant_id == tenant_id,
            Prediction.dataset_id == target_ds_id,
            Prediction.model_version == model_version,
        )
        .group_by(Employee.department)
        .order_by(func.count(Prediction.id).desc())
    )
    rows = (await db.execute(stmt)).all()

    # If no predictions exist yet, trigger run_batch_predictions
    if not rows:
        await run_batch_predictions(tenant_id, target_ds_id, model_version, db)
        rows = (await db.execute(stmt)).all()

    threshold = settings.privacy_suppression_threshold
    departments_list: List[DepartmentRiskCounts] = []
    suppressed_indices: List[int] = []

    for idx, r in enumerate(rows):
        dept_name = r.department or "General"
        total = int(r.total_count or 0)
        low = int(r.low_count or 0)
        med = int(r.med_count or 0)
        high = int(r.high_count or 0)

        if total < threshold:
            departments_list.append(
                DepartmentRiskCounts(
                    department=dept_name,
                    total_headcount=None,
                    low_risk_count=None,
                    medium_risk_count=None,
                    high_risk_count=None,
                    high_risk_percentage=None,
                    suppressed=True,
                    complementary_suppressed=False,
                )
            )
            suppressed_indices.append(idx)
        else:
            high_pct = round((high / total) * 100.0, 2) if total > 0 else 0.0
            departments_list.append(
                DepartmentRiskCounts(
                    department=dept_name,
                    total_headcount=total,
                    low_risk_count=low,
                    medium_risk_count=med,
                    high_risk_count=high,
                    high_risk_percentage=high_pct,
                    suppressed=False,
                    complementary_suppressed=False,
                )
            )

    # Complementary Suppression: if exactly 1 department is suppressed among >= 2 departments
    if len(suppressed_indices) == 1 and len(departments_list) > 1:
        # Find unsuppressed department with smallest total headcount
        unsuppressed = [
            (idx, d)
            for idx, d in enumerate(departments_list)
            if not d.suppressed and d.total_headcount is not None
        ]
        if unsuppressed:
            unsuppressed.sort(key=lambda x: x[1].total_headcount)
            comp_idx = unsuppressed[0][0]
            departments_list[comp_idx].total_headcount = None
            departments_list[comp_idx].low_risk_count = None
            departments_list[comp_idx].medium_risk_count = None
            departments_list[comp_idx].high_risk_count = None
            departments_list[comp_idx].high_risk_percentage = None
            departments_list[comp_idx].complementary_suppressed = True

    total_evaluated = sum(int(r.total_count or 0) for r in rows)
    response = RiskSummaryResponse(
        tenant_id=str(tenant_id),
        dataset_id=str(target_ds_id),
        model_version=model_version,
        total_evaluated=total_evaluated,
        suppressed_departments_count=len(suppressed_indices),
        departments=departments_list,
    )

    await set_metrics_cache(cache_key, response.model_dump(mode="json"))
    return response


async def get_predictions_paginated(
    tenant_id: uuid.UUID,
    dataset_id: Optional[uuid.UUID],
    department: Optional[str],
    risk_band: Optional[str],
    page: int,
    page_size: int,
    db: AsyncSession,
) -> PredictionListResponse:
    """
    Returns a paginated list of pseudonymous employee risk predictions for admins.
    Capped page_size. Departments with < 5 employees have individual records suppressed.
    """
    target_ds_id = await get_target_dataset_id(tenant_id, dataset_id, db)
    page_size = min(max(1, page_size), 100)
    page = max(1, page)
    offset = (page - 1) * page_size

    # Check department sizes in this dataset for small-unit suppression
    dept_sizes_stmt = (
        select(Employee.department, func.count(Employee.id))
        .where(Employee.tenant_id == tenant_id, Employee.dataset_id == target_ds_id)
        .group_by(Employee.department)
    )
    dept_counts = dict((await db.execute(dept_sizes_stmt)).all())
    suppressed_depts = {dept for dept, count in dept_counts.items() if count < settings.privacy_suppression_threshold}

    # Query predictions joined with employee metadata (department, job_level)
    base_query = (
        select(
            Prediction.employee_ref,
            Employee.department,
            Employee.job_level,
            Prediction.risk_band,
            Prediction.created_at,
        )
        .select_from(Prediction)
        .join(
            Employee,
            (Employee.tenant_id == Prediction.tenant_id)
            & (Employee.dataset_id == Prediction.dataset_id)
            & (Employee.employee_id == Prediction.employee_ref),
        )
        .where(
            Prediction.tenant_id == tenant_id,
            Prediction.dataset_id == target_ds_id,
        )
    )

    if department:
        base_query = base_query.where(Employee.department == department)
    if risk_band:
        base_query = base_query.where(Prediction.risk_band == risk_band)

    # Total count query
    count_query = select(func.count()).select_from(base_query.subquery())
    total_count = (await db.execute(count_query)).scalar_one()

    # Order by risk severity (High -> Medium -> Low), then employee_ref
    risk_order = case(
        (Prediction.risk_band == "High", 1),
        (Prediction.risk_band == "Medium", 2),
        (Prediction.risk_band == "Low", 3),
        else_=4,
    )
    items_query = base_query.order_by(risk_order, Prediction.employee_ref).offset(offset).limit(page_size)
    rows = (await db.execute(items_query)).all()

    items: List[PredictionItem] = []
    for r in rows:
        is_dept_suppressed = (r.department in suppressed_depts)
        items.append(
            PredictionItem(
                employee_ref=r.employee_ref,
                department=r.department,
                job_level=r.job_level if not is_dept_suppressed else None,
                risk_band=r.risk_band if not is_dept_suppressed else None,
                suppressed=is_dept_suppressed,
                created_at=r.created_at,
            )
        )

    return PredictionListResponse(
        dataset_id=str(target_ds_id),
        model_version=settings.ml_model_version,
        total=total_count,
        page=page,
        page_size=page_size,
        items=items,
    )


async def get_employee_explanation(
    tenant_id: uuid.UUID,
    employee_ref: str,
    dataset_id: Optional[uuid.UUID],
    db: AsyncSession,
) -> LocalExplanationResponse:
    """
    Returns the complete local SHAP explanation for an individual employee record.
    Enforces strict tenant isolation (returns 404 if not found under tenant).
    Checks config and tenant-level setting to disable individual explanations.
    """
    # 1. Check global config flag
    if not settings.individual_explanations_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Individual-level explanations are disabled by platform configuration.",
        )

    # 2. Check tenant-level setting
    tenant_stmt = select(Tenant).where(Tenant.id == tenant_id)
    tenant = (await db.execute(tenant_stmt)).scalar_one_or_none()
    if tenant and tenant.settings:
        if tenant.settings.get("individual_explanations_enabled") is False:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Individual-level explanations are disabled by institutional privacy policy.",
            )

    # 3. Query prediction strictly scoped to tenant_id
    pred_stmt = (
        select(Prediction)
        .options(selectinload(Prediction.explanation))
        .where(
            Prediction.tenant_id == tenant_id,
            Prediction.employee_ref == employee_ref,
        )
    )
    if dataset_id:
        pred_stmt = pred_stmt.where(Prediction.dataset_id == dataset_id)

    pred_stmt = pred_stmt.order_by(Prediction.created_at.desc()).limit(1)
    prediction = (await db.execute(pred_stmt)).scalar_one_or_none()

    if not prediction:
        # Strict isolation: 404 for non-existent or other tenant's reference
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee prediction record not found",
        )

    exp_obj = prediction.explanation
    if not exp_obj:
        # Generate on the fly if explanation record not yet stored
        emp_stmt = select(Employee).where(
            Employee.tenant_id == tenant_id,
            Employee.employee_id == employee_ref,
        ).limit(1)
        emp = (await db.execute(emp_stmt)).scalar_one_or_none()
        if not emp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee record not found",
            )
        records = [{
            "employee_ref": emp.employee_id,
            "department": emp.department or "General",
            "job_level": emp.job_level or "Associate",
            "tenure": float(emp.tenure or 1.0),
            "salary": float(emp.salary or 65000.0),
            "promoted_flag": int(emp.promoted_flag or 0),
        }]
        status_str, batch_result = await ml_client.predict_and_explain(records=records)
        if status_str == "ok" and batch_result and batch_result.predictions:
            p = batch_result.predictions[0]
            if p.explanation:
                exp_obj = Explanation(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    prediction_id=prediction.id,
                    base_value=p.explanation.base_value,
                    top_factors=[f.model_dump() for f in p.explanation.top_factors],
                    waterfall=[w.model_dump() for w in p.explanation.waterfall],
                )
                db.add(exp_obj)
                await db.commit()

    if not exp_obj:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Explanation currently unavailable for this record",
        )

    factors = [FactorItem(**f) for f in exp_obj.top_factors]
    waterfall = [WaterfallItem(**w) for w in exp_obj.waterfall]
    plain_sentences = [f.plain_text for f in factors[:3]]

    return LocalExplanationResponse(
        employee_ref=prediction.employee_ref,
        score=prediction.score,
        risk_band=prediction.risk_band,
        model_name=prediction.model_name,
        model_version=prediction.model_version,
        base_value=exp_obj.base_value,
        top_factors=factors,
        waterfall=waterfall,
        plain_language_sentences=plain_sentences,
        disclaimer=DISCLAIMER_TEXT,
    )
