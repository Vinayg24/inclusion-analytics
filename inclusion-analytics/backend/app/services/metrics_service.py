"""
Metrics service — calculations for the four core inclusion metrics.

1. Representation ratio: (group share of unit) / (group share of institution)
2. Promotion gap: promotion rate of group minus promotion rate of reference group (in percentage points)
3. Pay gap: (median pay ref - median pay group) / median pay ref * 100% (unadjusted & within-job-level)
4. Attrition rate: leavers / headcount per group

All queries and calculations are strictly tenant-isolated and dataset-scoped.
"""
from __future__ import annotations

import logging
import math
import time
from typing import Any
import uuid

import numpy as np
import pandas as pd
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee
from app.models.metric import (
    MetricAttrition,
    MetricPayGap,
    MetricPromotionGap,
    MetricRepresentation,
)
from app.services.uncertainty_service import (
    apply_benjamini_hochberg,
    compute_attrition_uncertainty,
    compute_pay_gap_uncertainty,
    compute_promotion_gap_uncertainty,
    compute_representation_uncertainty,
)

logger = logging.getLogger(__name__)


def _sanitize_float(val: Any) -> float | None:
    """Ensure value is a JSON/SQL-safe float, converting NaN/Inf/None to None."""
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, 4)
    except (TypeError, ValueError):
        return None


def _get_dimensions(df: pd.DataFrame, include_intersectional: bool = True) -> list[tuple[str, str]]:
    """
    Return list of (dimension_name, column_name_or_virtual) available in df.
    """
    dims: list[tuple[str, str]] = []
    if "gender" in df.columns:
        dims.append(("gender", "gender"))
    if "ethnicity" in df.columns:
        dims.append(("ethnicity", "ethnicity"))
    if include_intersectional and "gender" in df.columns and "ethnicity" in df.columns:
        dims.append(("intersectional", "_intersectional"))
    return dims


def _prepare_df(df: pd.DataFrame, include_intersectional: bool = True) -> pd.DataFrame:
    """Clean and normalize columns, adding intersectional compound key if requested."""
    df_clean = df.copy()

    for col in ["department", "job_level", "gender", "ethnicity"]:
        if col in df_clean.columns:
            df_clean[col] = df_clean[col].astype(str).str.strip()
            df_clean[col] = df_clean[col].replace(["", "nan", "None", "NULL"], np.nan)

    if include_intersectional and "gender" in df_clean.columns and "ethnicity" in df_clean.columns:
        # Create 'Female:Asian' only when both components are non-null
        valid_mask = df_clean["gender"].notna() & df_clean["ethnicity"].notna()
        df_clean["_intersectional"] = pd.Series(index=df_clean.index, dtype=object)
        df_clean.loc[valid_mask, "_intersectional"] = (
            df_clean.loc[valid_mask, "gender"] + ":" + df_clean.loc[valid_mask, "ethnicity"]
        )

    return df_clean


def calculate_representation(
    df: pd.DataFrame,
    tenant_id: uuid.UUID,
    dataset_id: uuid.UUID,
    include_intersectional: bool = True,
) -> list[MetricRepresentation]:
    """
    Representation ratio = (group's share of unit) / (group's share of institution).
    Computed for:
    - Department level (job_level = None)
    - Job level (department = None)
    - Institution baseline (department = None, job_level = None)
    """
    records: list[MetricRepresentation] = []
    n_inst = len(df)
    if n_inst == 0:
        return records

    df_clean = _prepare_df(df, include_intersectional=include_intersectional)
    dims = _get_dimensions(df_clean, include_intersectional=include_intersectional)

    departments = sorted([d for d in df_clean["department"].dropna().unique() if str(d).strip()]) if "department" in df_clean.columns else []
    job_levels = sorted([l for l in df_clean["job_level"].dropna().unique() if str(l).strip()]) if "job_level" in df_clean.columns else []

    for dim_name, col in dims:
        if col not in df_clean.columns:
            continue

        valid_df = df_clean[df_clean[col].notna()]
        if len(valid_df) == 0:
            continue

        groups = sorted(valid_df[col].unique())
        inst_counts = valid_df[col].value_counts().to_dict()
        n_dim_inst = len(valid_df)

        # 1. Institution-wide baseline (ratio = 1.0 by definition)
        for g in groups:
            n_group_inst = inst_counts.get(g, 0)
            inst_share = n_group_inst / n_dim_inst if n_dim_inst > 0 else 0.0

            records.append(
                MetricRepresentation(
                    id=uuid.uuid4(),
                    tenant_id=tenant_id,
                    dataset_id=dataset_id,
                    department=None,
                    job_level=None,
                    dimension=dim_name,
                    group_key=str(g),
                    group_size=int(n_group_inst),
                    value=1.0,
                    reference_value=_sanitize_float(inst_share),
                    ci_low=1.0,
                    ci_high=1.0,
                    n_boot=2000,
                    seed=42,
                    p_value=1.0,
                    significance="unclear",
                    details={
                        "unit_type": "institution",
                        "group_share": _sanitize_float(inst_share),
                        "inst_share": _sanitize_float(inst_share),
                        "unit_size": int(n_dim_inst),
                    },
                )
            )

        # 2. Department-level representation
        for dept in departments:
            dept_df = valid_df[valid_df["department"] == dept]
            n_dept = len(dept_df)
            if n_dept == 0:
                continue

            dept_counts = dept_df[col].value_counts().to_dict()

            for g in groups:
                n_group_dept = dept_counts.get(g, 0)
                inst_share = inst_counts.get(g, 0) / n_dim_inst if n_dim_inst > 0 else 0.0
                dept_share = n_group_dept / n_dept if n_dept > 0 else 0.0

                ratio: float | None = None
                if inst_share > 0:
                    ratio = dept_share / inst_share

                # Calculate uncertainty
                unit_indicators = (dept_df[col] == g).astype(int).values
                unc = compute_representation_uncertainty(
                    unit_indicators=unit_indicators,
                    inst_share=inst_share,
                    n_boot=2000,
                    seed=42,
                    min_size=30,
                    is_suppressed=(n_group_dept < 5),
                )

                records.append(
                    MetricRepresentation(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        dataset_id=dataset_id,
                        department=dept,
                        job_level=None,
                        dimension=dim_name,
                        group_key=str(g),
                        group_size=int(n_group_dept),
                        value=_sanitize_float(ratio),
                        reference_value=_sanitize_float(inst_share),
                        ci_low=unc["ci_low"],
                        ci_high=unc["ci_high"],
                        n_boot=unc["n_boot"],
                        seed=unc["seed"],
                        p_value=unc["p_value"],
                        significance=unc["significance"],
                        details={
                            "unit_type": "department",
                            "group_share": _sanitize_float(dept_share),
                            "inst_share": _sanitize_float(inst_share),
                            "unit_size": int(n_dept),
                        },
                    )
                )

        # 3. Job-level representation
        for level in job_levels:
            lvl_df = valid_df[valid_df["job_level"] == level]
            n_lvl = len(lvl_df)
            if n_lvl == 0:
                continue

            lvl_counts = lvl_df[col].value_counts().to_dict()

            for g in groups:
                n_group_lvl = lvl_counts.get(g, 0)
                inst_share = inst_counts.get(g, 0) / n_dim_inst if n_dim_inst > 0 else 0.0
                lvl_share = n_group_lvl / n_lvl if n_lvl > 0 else 0.0

                ratio = None
                if inst_share > 0:
                    ratio = lvl_share / inst_share

                unit_indicators = (lvl_df[col] == g).astype(int).values
                unc = compute_representation_uncertainty(
                    unit_indicators=unit_indicators,
                    inst_share=inst_share,
                    n_boot=2000,
                    seed=42,
                    min_size=30,
                    is_suppressed=(n_group_lvl < 5),
                )

                records.append(
                    MetricRepresentation(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        dataset_id=dataset_id,
                        department=None,
                        job_level=level,
                        dimension=dim_name,
                        group_key=str(g),
                        group_size=int(n_group_lvl),
                        value=_sanitize_float(ratio),
                        reference_value=_sanitize_float(inst_share),
                        ci_low=unc["ci_low"],
                        ci_high=unc["ci_high"],
                        n_boot=unc["n_boot"],
                        seed=unc["seed"],
                        p_value=unc["p_value"],
                        significance=unc["significance"],
                        details={
                            "unit_type": "job_level",
                            "group_share": _sanitize_float(lvl_share),
                            "inst_share": _sanitize_float(inst_share),
                            "unit_size": int(n_lvl),
                        },
                    )
                )

    return records


def calculate_promotion_gap(
    df: pd.DataFrame,
    tenant_id: uuid.UUID,
    dataset_id: uuid.UUID,
    include_intersectional: bool = True,
) -> list[MetricPromotionGap]:
    """
    Promotion gap = promotion rate of group minus promotion rate of reference group (in percentage points).
    Reference group = all other employees in the same unit combined.
    """
    records: list[MetricPromotionGap] = []
    if len(df) == 0:
        return records

    df_clean = _prepare_df(df, include_intersectional=include_intersectional)
    dims = _get_dimensions(df_clean, include_intersectional=include_intersectional)

    has_promoted_col = "promoted_flag" in df_clean.columns and df_clean["promoted_flag"].notna().any()

    departments = sorted([d for d in df_clean["department"].dropna().unique() if str(d).strip()]) if "department" in df_clean.columns else []

    # Units to evaluate: each department, plus whole institution (dept=None)
    units: list[tuple[str | None, pd.DataFrame]] = [(None, df_clean)]
    for dept in departments:
        units.append((dept, df_clean[df_clean["department"] == dept]))

    for dept_name, unit_df in units:
        n_unit = len(unit_df)
        if n_unit == 0:
            continue

        for dim_name, col in dims:
            if col not in unit_df.columns:
                continue

            valid_unit = unit_df[unit_df[col].notna()]
            if len(valid_df := valid_unit) == 0:
                continue

            groups = sorted(valid_df[col].unique())
            n_valid_unit = len(valid_df)

            for g in groups:
                group_mask = valid_df[col] == g
                ref_mask = ~group_mask

                group_df = valid_df[group_mask]
                ref_df = valid_df[ref_mask]

                n_group = len(group_df)
                n_ref = len(ref_df)

                if not has_promoted_col:
                    records.append(
                        MetricPromotionGap(
                            id=uuid.uuid4(),
                            tenant_id=tenant_id,
                            dataset_id=dataset_id,
                            department=dept_name,
                            job_level=None,
                            dimension=dim_name,
                            group_key=str(g),
                            group_size=int(n_group),
                            value=None,
                            reference_value=None,
                            details={"reason": "missing_promoted_flag", "ref_size": int(n_ref)},
                        )
                    )
                    continue

                promoted_group = int((group_df["promoted_flag"] == True).sum())
                promoted_ref = int((ref_df["promoted_flag"] == True).sum())

                group_rate = (promoted_group / n_group * 100.0) if n_group > 0 else None
                ref_rate = (promoted_ref / n_ref * 100.0) if n_ref > 0 else None

                gap: float | None = None
                if group_rate is not None and ref_rate is not None:
                    gap = group_rate - ref_rate

                g_promos = (group_df["promoted_flag"] == True).astype(int).values
                r_promos = (ref_df["promoted_flag"] == True).astype(int).values
                unc = compute_promotion_gap_uncertainty(
                    group_promotions=g_promos,
                    ref_promotions=r_promos,
                    n_boot=2000,
                    seed=42,
                    min_size=30,
                    is_suppressed=(n_group < 5 or n_ref < 5),
                )

                records.append(
                    MetricPromotionGap(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        dataset_id=dataset_id,
                        department=dept_name,
                        job_level=None,
                        dimension=dim_name,
                        group_key=str(g),
                        group_size=int(n_group),
                        value=_sanitize_float(gap),
                        reference_value=_sanitize_float(ref_rate),
                        ci_low=unc["ci_low"],
                        ci_high=unc["ci_high"],
                        n_boot=unc["n_boot"],
                        seed=unc["seed"],
                        p_value=unc["p_value"],
                        significance=unc["significance"],
                        details={
                            "group_promotions": promoted_group,
                            "group_rate": _sanitize_float(group_rate),
                            "ref_size": int(n_ref),
                            "ref_promotions": promoted_ref,
                            "ref_rate": _sanitize_float(ref_rate),
                        },
                    )
                )

    return records


def calculate_pay_gap(
    df: pd.DataFrame,
    tenant_id: uuid.UUID,
    dataset_id: uuid.UUID,
    include_intersectional: bool = True,
) -> list[MetricPayGap]:
    """
    Pay gap = (median pay ref - median pay group) / median pay ref * 100%.
    Computed for:
    1. Unadjusted (department-wide, job_level=None)
    2. Within-job-level (department=dept, job_level=level)
    3. Institution-wide unadjusted (department=None, job_level=None)
    4. Institution-wide within-job-level (department=None, job_level=level)
    """
    records: list[MetricPayGap] = []
    if len(df) == 0:
        return records

    df_clean = _prepare_df(df, include_intersectional=include_intersectional)
    dims = _get_dimensions(df_clean, include_intersectional=include_intersectional)

    has_salary = (
        "salary" in df_clean.columns
        and df_clean["salary"].notna().any()
        and (df_clean["salary"] > 0).any()
    )

    departments = sorted([d for d in df_clean["department"].dropna().unique() if str(d).strip()]) if "department" in df_clean.columns else []
    job_levels = sorted([l for l in df_clean["job_level"].dropna().unique() if str(l).strip()]) if "job_level" in df_clean.columns else []

    # Units: (dept, job_level, unit_df)
    unit_configs: list[tuple[str | None, str | None, pd.DataFrame]] = []

    # 1. Institutional unadjusted
    unit_configs.append((None, None, df_clean))

    # 2. Institutional within-job-level
    for lvl in job_levels:
        unit_configs.append((None, lvl, df_clean[df_clean["job_level"] == lvl]))

    # 3. Department unadjusted
    for dept in departments:
        dept_df = df_clean[df_clean["department"] == dept]
        unit_configs.append((dept, None, dept_df))

        # 4. Department within-job-level
        for lvl in job_levels:
            dept_lvl_df = dept_df[dept_df["job_level"] == lvl]
            if len(dept_lvl_df) > 0:
                unit_configs.append((dept, lvl, dept_lvl_df))

    for dept_name, lvl_name, unit_df in unit_configs:
        n_unit = len(unit_df)
        if n_unit == 0:
            continue

        for dim_name, col in dims:
            if col not in unit_df.columns:
                continue

            valid_unit = unit_df[unit_df[col].notna()]
            if len(valid_unit) == 0:
                continue

            groups = sorted(valid_unit[col].unique())

            for g in groups:
                group_mask = valid_unit[col] == g
                ref_mask = ~group_mask

                group_df = valid_unit[group_mask]
                ref_df = valid_unit[ref_mask]

                n_group = len(group_df)
                n_ref = len(ref_df)

                if not has_salary:
                    records.append(
                        MetricPayGap(
                            id=uuid.uuid4(),
                            tenant_id=tenant_id,
                            dataset_id=dataset_id,
                            department=dept_name,
                            job_level=lvl_name,
                            dimension=dim_name,
                            group_key=str(g),
                            group_size=int(n_group),
                            value=None,
                            reference_value=None,
                            details={"status": "missing_salary", "reason": "No valid salary data provided"},
                        )
                    )
                    continue

                group_salaries = group_df["salary"].dropna()
                ref_salaries = ref_df["salary"].dropna()

                if len(group_salaries) == 0 or len(ref_salaries) == 0:
                    records.append(
                        MetricPayGap(
                            id=uuid.uuid4(),
                            tenant_id=tenant_id,
                            dataset_id=dataset_id,
                            department=dept_name,
                            job_level=lvl_name,
                            dimension=dim_name,
                            group_key=str(g),
                            group_size=int(n_group),
                            value=None,
                            reference_value=None,
                            details={
                                "status": "insufficient_data",
                                "group_salary_count": len(group_salaries),
                                "ref_salary_count": len(ref_salaries),
                            },
                        )
                    )
                    continue

                med_group = float(group_salaries.median())
                med_ref = float(ref_salaries.median())

                gap: float | None = None
                if med_ref > 0:
                    gap = ((med_ref - med_group) / med_ref) * 100.0

                g_sals = group_salaries.values
                r_sals = ref_salaries.values
                unc = compute_pay_gap_uncertainty(
                    group_salaries=g_sals,
                    ref_salaries=r_sals,
                    n_boot=2000,
                    seed=42,
                    min_size=30,
                    is_suppressed=(n_group < 5 or n_ref < 5),
                )

                records.append(
                    MetricPayGap(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        dataset_id=dataset_id,
                        department=dept_name,
                        job_level=lvl_name,
                        dimension=dim_name,
                        group_key=str(g),
                        group_size=int(n_group),
                        value=_sanitize_float(gap),
                        reference_value=_sanitize_float(med_ref),
                        ci_low=unc["ci_low"],
                        ci_high=unc["ci_high"],
                        n_boot=unc["n_boot"],
                        seed=unc["seed"],
                        p_value=unc["p_value"],
                        significance=unc["significance"],
                        details={
                            "status": "ok",
                            "group_median": _sanitize_float(med_group),
                            "ref_median": _sanitize_float(med_ref),
                            "ref_size": int(n_ref),
                        },
                    )
                )

    return records


def calculate_attrition(
    df: pd.DataFrame,
    tenant_id: uuid.UUID,
    dataset_id: uuid.UUID,
    include_intersectional: bool = True,
) -> list[MetricAttrition]:
    """
    Attrition rate by group = leavers (attrited_flag == True) / headcount per group * 100%.
    """
    records: list[MetricAttrition] = []
    if len(df) == 0:
        return records

    df_clean = _prepare_df(df, include_intersectional=include_intersectional)
    dims = _get_dimensions(df_clean, include_intersectional=include_intersectional)

    has_attrition = "attrited_flag" in df_clean.columns and df_clean["attrited_flag"].notna().any()

    departments = sorted([d for d in df_clean["department"].dropna().unique() if str(d).strip()]) if "department" in df_clean.columns else []

    # Units: (dept, unit_df)
    units: list[tuple[str | None, pd.DataFrame]] = [(None, df_clean)]
    for dept in departments:
        units.append((dept, df_clean[df_clean["department"] == dept]))

    for dept_name, unit_df in units:
        n_unit = len(unit_df)
        if n_unit == 0:
            continue

        for dim_name, col in dims:
            if col not in unit_df.columns:
                continue

            valid_unit = unit_df[unit_df[col].notna()]
            if len(valid_unit) == 0:
                continue

            groups = sorted(valid_unit[col].unique())

            for g in groups:
                group_mask = valid_unit[col] == g
                ref_mask = ~group_mask

                group_df = valid_unit[group_mask]
                ref_df = valid_unit[ref_mask]

                n_group = len(group_df)
                n_ref = len(ref_df)

                if not has_attrition:
                    records.append(
                        MetricAttrition(
                            id=uuid.uuid4(),
                            tenant_id=tenant_id,
                            dataset_id=dataset_id,
                            department=dept_name,
                            job_level=None,
                            dimension=dim_name,
                            group_key=str(g),
                            group_size=int(n_group),
                            value=None,
                            reference_value=None,
                            details={"reason": "missing_attrited_flag"},
                        )
                    )
                    continue

                leavers_group = int((group_df["attrited_flag"] == True).sum())
                leavers_ref = int((ref_df["attrited_flag"] == True).sum())

                rate_group = (leavers_group / n_group * 100.0) if n_group > 0 else None
                rate_ref = (leavers_ref / n_ref * 100.0) if n_ref > 0 else None

                g_leavers = (group_df["attrited_flag"] == True).astype(int).values
                r_leavers = (ref_df["attrited_flag"] == True).astype(int).values
                unc = compute_attrition_uncertainty(
                    group_leavers=g_leavers,
                    ref_leavers=r_leavers,
                    n_boot=2000,
                    seed=42,
                    min_size=30,
                    is_suppressed=(n_group < 5 or n_ref < 5),
                )

                records.append(
                    MetricAttrition(
                        id=uuid.uuid4(),
                        tenant_id=tenant_id,
                        dataset_id=dataset_id,
                        department=dept_name,
                        job_level=None,
                        dimension=dim_name,
                        group_key=str(g),
                        group_size=int(n_group),
                        value=_sanitize_float(rate_group),
                        reference_value=_sanitize_float(rate_ref),
                        ci_low=unc["ci_low"],
                        ci_high=unc["ci_high"],
                        n_boot=unc["n_boot"],
                        seed=unc["seed"],
                        p_value=unc["p_value"],
                        significance=unc["significance"],
                        details={
                            "leavers": leavers_group,
                            "group_size": int(n_group),
                            "ref_leavers": leavers_ref,
                            "ref_size": int(n_ref),
                        },
                    )
                )

    return records


async def recompute_metrics(
    tenant_id: uuid.UUID,
    dataset_id: uuid.UUID,
    db: AsyncSession,
    include_intersectional: bool = True,
) -> dict[str, Any]:
    """
    Idempotent pipeline:
    1. Loads all employee records strictly scoped to (tenant_id, dataset_id).
    2. Deletes any pre-existing metric rows for (tenant_id, dataset_id) across all 4 tables.
    3. Computes representation, promotion gap, pay gap, and attrition.
    4. Persists the new metric rows atomically.
    5. Returns computation summary.
    """
    start_time = time.perf_counter()
    logger.info(
        "Starting metrics recomputation for tenant %s, dataset %s...",
        tenant_id,
        dataset_id,
    )

    # 1. Fetch tenant employees for this dataset
    stmt = (
        select(Employee)
        .where(
            Employee.tenant_id == tenant_id,
            Employee.dataset_id == dataset_id,
        )
    )
    result = await db.execute(stmt)
    employees = result.scalars().all()

    if not employees:
        logger.warning(
            "No employee records found for tenant %s, dataset %s. Metric recomputation skipped.",
            tenant_id,
            dataset_id,
        )
        return {
            "representation": 0,
            "promotion_gap": 0,
            "pay_gap": 0,
            "attrition": 0,
            "total": 0,
            "elapsed_seconds": round(time.perf_counter() - start_time, 3),
        }

    # Convert to pandas DataFrame for vectorized calculations
    data = [
        {
            "employee_id": e.employee_id,
            "department": e.department,
            "gender": e.gender,
            "ethnicity": e.ethnicity,
            "tenure": e.tenure,
            "job_level": e.job_level,
            "salary": e.salary,
            "promoted_flag": e.promoted_flag,
            "attrited_flag": e.attrited_flag,
            "hire_date": e.hire_date,
        }
        for e in employees
    ]
    df = pd.DataFrame(data)

    # 2. Compute metrics
    rep_metrics = calculate_representation(
        df, tenant_id=tenant_id, dataset_id=dataset_id, include_intersectional=include_intersectional
    )
    promo_metrics = calculate_promotion_gap(
        df, tenant_id=tenant_id, dataset_id=dataset_id, include_intersectional=include_intersectional
    )
    pay_metrics = calculate_pay_gap(
        df, tenant_id=tenant_id, dataset_id=dataset_id, include_intersectional=include_intersectional
    )
    att_metrics = calculate_attrition(
        df, tenant_id=tenant_id, dataset_id=dataset_id, include_intersectional=include_intersectional
    )

    # Apply Benjamini-Hochberg False Discovery Rate control across each metric family
    apply_benjamini_hochberg(rep_metrics)
    apply_benjamini_hochberg(promo_metrics)
    apply_benjamini_hochberg(pay_metrics)
    apply_benjamini_hochberg(att_metrics)

    # 3. Idempotent replacement: delete existing rows for this dataset & tenant
    await db.execute(
        delete(MetricRepresentation).where(
            MetricRepresentation.tenant_id == tenant_id,
            MetricRepresentation.dataset_id == dataset_id,
        )
    )
    await db.execute(
        delete(MetricPromotionGap).where(
            MetricPromotionGap.tenant_id == tenant_id,
            MetricPromotionGap.dataset_id == dataset_id,
        )
    )
    await db.execute(
        delete(MetricPayGap).where(
            MetricPayGap.tenant_id == tenant_id,
            MetricPayGap.dataset_id == dataset_id,
        )
    )
    await db.execute(
        delete(MetricAttrition).where(
            MetricAttrition.tenant_id == tenant_id,
            MetricAttrition.dataset_id == dataset_id,
        )
    )

    # 4. Insert computed records
    db.add_all(rep_metrics)
    db.add_all(promo_metrics)
    db.add_all(pay_metrics)
    db.add_all(att_metrics)
    await db.flush()

    total_rows = len(rep_metrics) + len(promo_metrics) + len(pay_metrics) + len(att_metrics)
    elapsed = round(time.perf_counter() - start_time, 3)

    logger.info(
        "Completed metrics recomputation for tenant %s, dataset %s: %d total rows in %.3fs "
        "(rep=%d, promo=%d, pay=%d, att=%d)",
        tenant_id,
        dataset_id,
        total_rows,
        elapsed,
        len(rep_metrics),
        len(promo_metrics),
        len(pay_metrics),
        len(att_metrics),
    )

    return {
        "representation": len(rep_metrics),
        "promotion_gap": len(promo_metrics),
        "pay_gap": len(pay_metrics),
        "attrition": len(att_metrics),
        "total": total_rows,
        "elapsed_seconds": elapsed,
    }
