"""
Cohort-based Markov flow model and Monte Carlo scenario simulator.
Estimates empirical promotion, attrition, and hiring rates, and projects
demographic representation across job levels with 80% uncertainty bands.
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dataset import Dataset
from app.models.dataset_source import DatasetSource
from app.models.employee import Employee
from app.schemas.simulation import (
    SimulationRequest,
    SimulationResponse,
    YearlyProjection,
    LevelProjectionItem,
    ModelAssumptions,
    NotModelledGroup,
)

logger = logging.getLogger(__name__)

SUPPRESSION_THRESHOLD = 5


class SimulationCapabilityGatedError(Exception):
    """Raised when a dataset lacks longitudinal promotion/attrition event tracking."""
    pass


def sort_job_levels(levels: List[str]) -> List[str]:
    """Sort job levels in ascending order of seniority using known hierarchies."""
    hierarchy_ranks = {
        # Standard corporate
        "entry": 1, "junior": 1, "l1": 1,
        "associate": 2, "mid": 2, "mid-level": 2, "l2": 2,
        "senior": 3, "l3": 3,
        "lead": 4, "staff": 4, "lead / staff": 4, "principal": 4, "l4": 4,
        "director": 5, "executive": 5, "principal / executive": 5, "vp": 5, "l5": 5,
        # Academic ranks
        "postdoc": 1, "lecturer": 1,
        "assistant professor": 2,
        "associate professor": 3,
        "full professor": 4, "professor": 4,
        "chair": 5, "dean": 5,
    }

    def _rank(lvl: str) -> Tuple[int, str]:
        clean = lvl.strip().lower()
        return (hierarchy_ranks.get(clean, 99), lvl)

    return sorted(levels, key=_rank)


def simulate_cohort_monte_carlo(
    levels: List[str],
    focal_initial: Dict[str, int],
    ref_initial: Dict[str, int],
    p_focal: float,
    p_ref: float,
    a_focal: float,
    a_ref: float,
    h_focal: float,
    years: int,
    n_simulations: int,
    seed: int,
    suppression_threshold: int = SUPPRESSION_THRESHOLD,
) -> List[YearlyProjection]:
    """
    Monte Carlo cohort state projection over job levels.
    Evaluates N stochastic paths and computes median, p10, and p90.
    """
    rng = np.random.default_rng(seed)
    num_levels = len(levels)

    # Initial vectors (shape: num_levels)
    h0_f = np.array([focal_initial.get(lvl, 0) for lvl in levels], dtype=np.int64)
    h0_r = np.array([ref_initial.get(lvl, 0) for lvl in levels], dtype=np.int64)

    # Arrays to store simulation paths: shape (n_simulations, years + 1, num_levels)
    paths_f = np.zeros((n_simulations, years + 1, num_levels), dtype=np.int64)
    paths_r = np.zeros((n_simulations, years + 1, num_levels), dtype=np.int64)

    for m in range(n_simulations):
        curr_f = h0_f.copy()
        curr_r = h0_r.copy()
        paths_f[m, 0, :] = curr_f
        paths_r[m, 0, :] = curr_r

        for t in range(years):
            # 1. Departures (Binomial)
            dep_f = rng.binomial(curr_f, np.clip(a_focal, 0.0, 1.0))
            dep_r = rng.binomial(curr_r, np.clip(a_ref, 0.0, 1.0))

            remaining_f = curr_f - dep_f
            remaining_r = curr_r - dep_r

            # 2. Promotions (Binomial, from level j to j+1, excluding highest level)
            promo_f = np.zeros(num_levels, dtype=np.int64)
            promo_r = np.zeros(num_levels, dtype=np.int64)
            if num_levels > 1:
                promo_f[:-1] = rng.binomial(remaining_f[:-1], np.clip(p_focal, 0.0, 1.0))
                promo_r[:-1] = rng.binomial(remaining_r[:-1], np.clip(p_ref, 0.0, 1.0))

            # 3. Vacancy Replacement Hiring
            total_vacancies = dep_f + dep_r
            hires_f = rng.binomial(total_vacancies, np.clip(h_focal, 0.0, 1.0))
            hires_r = total_vacancies - hires_f

            # 4. Update Headcounts for t + 1
            incoming_promo_f = np.zeros(num_levels, dtype=np.int64)
            incoming_promo_r = np.zeros(num_levels, dtype=np.int64)
            if num_levels > 1:
                incoming_promo_f[1:] = promo_f[:-1]
                incoming_promo_r[1:] = promo_r[:-1]

            curr_f = remaining_f - promo_f + incoming_promo_f + hires_f
            curr_r = remaining_r - promo_r + incoming_promo_r + hires_r

            paths_f[m, t + 1, :] = curr_f
            paths_r[m, t + 1, :] = curr_r

    # Compute statistics across paths for each year
    projections: List[YearlyProjection] = []

    for t in range(years + 1):
        # Overall totals across all levels
        total_f_paths = paths_f[:, t, :].sum(axis=1)  # shape (N,)
        total_r_paths = paths_r[:, t, :].sum(axis=1)  # shape (N,)
        total_org_paths = total_f_paths + total_r_paths

        # Representation ratio paths
        with np.errstate(divide="ignore", invalid="ignore"):
            rep_paths = np.where(total_org_paths > 0, total_f_paths / total_org_paths, 0.0)

        # Percentiles
        rep_median = float(np.median(rep_paths))
        rep_p10 = float(np.percentile(rep_paths, 10))
        rep_p90 = float(np.percentile(rep_paths, 90))

        med_f = int(np.median(total_f_paths))
        med_total = int(np.median(total_org_paths))

        overall_suppressed = med_f < suppression_threshold or (med_total - med_f) < suppression_threshold

        # Level breakdowns
        level_items: List[LevelProjectionItem] = []
        for j, lvl in enumerate(levels):
            lvl_f_paths = paths_f[:, t, j]
            lvl_r_paths = paths_r[:, t, j]
            lvl_tot_paths = lvl_f_paths + lvl_r_paths

            with np.errstate(divide="ignore", invalid="ignore"):
                lvl_rep_paths = np.where(lvl_tot_paths > 0, lvl_f_paths / lvl_tot_paths, 0.0)

            lvl_med_f = int(np.median(lvl_f_paths))
            lvl_med_tot = int(np.median(lvl_tot_paths))
            lvl_med_rep = float(np.median(lvl_rep_paths))

            lvl_suppressed = lvl_med_f < suppression_threshold or (lvl_med_tot - lvl_med_f) < suppression_threshold

            level_items.append(
                LevelProjectionItem(
                    level=lvl,
                    focal_headcount_median=None if lvl_suppressed else lvl_med_f,
                    total_headcount_median=None if lvl_suppressed else lvl_med_tot,
                    representation_median=None if lvl_suppressed else round(lvl_med_rep, 4),
                    suppressed=lvl_suppressed,
                )
            )

        projections.append(
            YearlyProjection(
                year=t,
                representation_median=None if overall_suppressed else round(rep_median, 4),
                representation_p10=None if overall_suppressed else round(rep_p10, 4),
                representation_p90=None if overall_suppressed else round(rep_p90, 4),
                focal_headcount_median=None if overall_suppressed else med_f,
                total_headcount_median=None if overall_suppressed else med_total,
                suppressed=overall_suppressed,
                levels=level_items,
            )
        )

    return projections


async def run_scenario_simulation(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    request: SimulationRequest,
) -> SimulationResponse:
    """
    Main service method to orchestrate cohort scenario simulation.
    Enforces capability gating, estimates transition parameters,
    and runs Monte Carlo projections for baseline vs scenario.
    """
    # 1. Fetch Dataset
    if request.dataset_id:
        dataset = await db.get(Dataset, request.dataset_id)
    else:
        ds_stmt = (
            select(Dataset)
            .where(
                Dataset.tenant_id == tenant_id,
                Dataset.status.in_(["completed", "ready"]),
            )
            .order_by(Dataset.uploaded_at.desc())
            .limit(1)
        )
        dataset = (await db.execute(ds_stmt)).scalar_one_or_none()

    if not dataset:
        raise ValueError("No completed dataset available for this tenant.")

    # 2. Capability Gating
    source_stmt = select(DatasetSource).where(DatasetSource.dataset_id == dataset.id)
    dataset_source = (await db.execute(source_stmt)).scalar_one_or_none()
    if dataset_source:
        caps = dataset_source.capabilities or {}
        if not caps.get("can_calculate_promotion", True) or not caps.get("can_calculate_attrition", True) or not caps.get("can_run_simulation", True):
            raise SimulationCapabilityGatedError(
                "Dataset capabilities do not permit scenario simulation (requires longitudinal promotion and attrition history; public survey datasets lack longitudinal tracking)."
            )

    # 3. Fetch Employees & Build DataFrame
    emp_stmt = select(Employee).where(
        Employee.tenant_id == tenant_id,
        Employee.dataset_id == dataset.id,
    )
    employees = (await db.execute(emp_stmt)).scalars().all()

    if not employees:
        raise ValueError("Dataset contains zero employee records.")

    records = [
        {
            "job_level": e.job_level or "Standard",
            "gender": e.gender,
            "ethnicity": e.ethnicity,
            "promoted": bool(e.promoted_flag) if e.promoted_flag is not None else False,
            "attrited": bool(e.attrited_flag) if e.attrited_flag is not None else False,
            "tenure": e.tenure or 0.0,
        }
        for e in employees
    ]
    df = pd.DataFrame(records)

    dim_col = "gender" if request.dimension.lower() == "gender" else "ethnicity"
    if dim_col not in df.columns:
        raise ValueError(f"Demographic dimension '{request.dimension}' not found in employee records.")

    # Filter valid demographic entries
    df_valid = df[df[dim_col].notna() & (df[dim_col] != "")].copy()
    if df_valid.empty:
        raise ValueError(f"No valid demographic records found for dimension '{request.dimension}'.")

    # 4. Group Auditing & Small Cell Exclusion
    group_counts = df_valid[dim_col].value_counts().to_dict()
    not_modelled: List[NotModelledGroup] = []

    for grp, cnt in group_counts.items():
        if cnt < SUPPRESSION_THRESHOLD:
            not_modelled.append(
                NotModelledGroup(
                    group=grp,
                    reason=f"Observed count (n={cnt}) below privacy suppression threshold (k={SUPPRESSION_THRESHOLD}); rates cannot be estimated reliably.",
                )
            )

    focal_group = request.focal_group
    if focal_group not in group_counts or group_counts[focal_group] < SUPPRESSION_THRESHOLD:
        raise ValueError(
            f"Focal group '{focal_group}' contains fewer than {SUPPRESSION_THRESHOLD} individuals and cannot be modelled under privacy rules."
        )

    # Reference group selection (default to largest other group)
    ref_group = request.reference_group
    if not ref_group:
        candidates = [g for g in group_counts.keys() if g != focal_group and group_counts[g] >= SUPPRESSION_THRESHOLD]
        if not candidates:
            raise ValueError("No suitable reference comparison group found with sufficient sample size.")
        ref_group = candidates[0]

    # Filter cohort strictly to focal and reference
    df_cohort = df_valid[df_valid[dim_col].isin([focal_group, ref_group])].copy()

    # 5. Job Levels
    raw_levels = df_cohort["job_level"].unique().tolist()
    sorted_levels = sort_job_levels(raw_levels)

    # 6. Baseline Empirical Rate Estimations
    focal_df = df_cohort[df_cohort[dim_col] == focal_group]
    ref_df = df_cohort[df_cohort[dim_col] == ref_group]

    n_f = len(focal_df)
    n_r = len(ref_df)

    p_focal_base = float(focal_df["promoted"].mean()) if n_f > 0 else 0.08
    p_ref_base = float(ref_df["promoted"].mean()) if n_r > 0 else 0.12

    a_focal_base = float(focal_df["attrited"].mean()) if n_f > 0 else 0.10
    a_ref_base = float(ref_df["attrited"].mean()) if n_r > 0 else 0.10

    # Hiring mix proxy (recent tenure < 1.0 or entry level, default to overall proportion)
    recent_hires = df_cohort[df_cohort["tenure"] <= 1.0]
    if len(recent_hires) >= 10:
        h_focal_base = float((recent_hires[dim_col] == focal_group).mean())
    else:
        h_focal_base = float(n_f / (n_f + n_r))
    h_ref_base = 1.0 - h_focal_base

    # 7. Scenario Parameter Adjustments
    promo_reduction = request.promotion_gap_reduction_pct / 100.0
    promo_gap = max(0.0, p_ref_base - p_focal_base)
    p_focal_scen = p_focal_base + (promo_reduction * promo_gap)
    p_ref_scen = p_ref_base

    att_shift = request.attrition_delta_pct / 100.0
    a_focal_scen = float(np.clip(a_focal_base + att_shift, 0.01, 0.95))
    a_ref_scen = a_ref_base

    if request.target_hiring_pct is not None:
        h_focal_scen = float(np.clip(request.target_hiring_pct / 100.0, 0.0, 1.0))
    else:
        h_focal_scen = h_focal_base
    h_ref_scen = 1.0 - h_focal_scen

    # Initial headcounts by level
    focal_counts = focal_df["job_level"].value_counts().to_dict()
    ref_counts = ref_df["job_level"].value_counts().to_dict()

    seed = request.seed if request.seed is not None else 42

    # 8. Run Baseline Projection
    baseline_proj = simulate_cohort_monte_carlo(
        levels=sorted_levels,
        focal_initial=focal_counts,
        ref_initial=ref_counts,
        p_focal=p_focal_base,
        p_ref=p_ref_base,
        a_focal=a_focal_base,
        a_ref=a_ref_base,
        h_focal=h_focal_base,
        years=request.years,
        n_simulations=request.n_simulations,
        seed=seed,
    )

    # 9. Run Scenario Projection
    scenario_proj = simulate_cohort_monte_carlo(
        levels=sorted_levels,
        focal_initial=focal_counts,
        ref_initial=ref_counts,
        p_focal=p_focal_scen,
        p_ref=p_ref_scen,
        a_focal=a_focal_scen,
        a_ref=a_ref_scen,
        h_focal=h_focal_scen,
        years=request.years,
        n_simulations=request.n_simulations,
        seed=seed,
    )

    assumptions = ModelAssumptions(
        baseline_promotion_rates={focal_group: round(p_focal_base, 4), ref_group: round(p_ref_base, 4)},
        scenario_promotion_rates={focal_group: round(p_focal_scen, 4), ref_group: round(p_ref_scen, 4)},
        baseline_attrition_rates={focal_group: round(a_focal_base, 4), ref_group: round(a_ref_base, 4)},
        scenario_attrition_rates={focal_group: round(a_focal_scen, 4), ref_group: round(a_ref_scen, 4)},
        baseline_hiring_mix={focal_group: round(h_focal_base, 4), ref_group: round(h_ref_base, 4)},
        scenario_hiring_mix={focal_group: round(h_focal_scen, 4), ref_group: round(h_ref_scen, 4)},
        job_levels=sorted_levels,
        sample_sizes={focal_group: n_f, ref_group: n_r},
    )

    return SimulationResponse(
        status="ok",
        dimension=request.dimension,
        focal_group=focal_group,
        reference_group=ref_group,
        years=request.years,
        n_simulations=request.n_simulations,
        seed=seed,
        baseline=baseline_proj,
        scenario=scenario_proj,
        assumptions=assumptions,
        not_modelled=not_modelled,
    )

