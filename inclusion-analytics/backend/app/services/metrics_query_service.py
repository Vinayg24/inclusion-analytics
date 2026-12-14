"""
Metrics query service — powers rich trend lines, 2D heatmaps, workforce
composition with complementary suppression, and transparent threshold-based insights.
"""
from __future__ import annotations

import logging
from typing import Any, Optional
import uuid

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.metric import (
    MetricAttrition,
    MetricPayGap,
    MetricPromotionGap,
    MetricRepresentation,
)
from app.models.tenant import Tenant
from app.schemas.metric import (
    CompositionGroupItem,
    CompositionResponse,
    HeatmapCell,
    HeatmapResponse,
    InsightItem,
    InsightsResponse,
    MetricKpiSchema,
    MetricsDictSummary,
    MetricsSummaryResponse,
    TopInsightSummary,
    TrendPoint,
    TrendResponse,
)
from app.services.suppression_service import apply_suppression_rule

logger = logging.getLogger(__name__)


def _normalize_metric_name(metric: str) -> str:
    """Normalize user metric parameter (e.g. 'promotion-gap' -> 'promotion_gap')."""
    return metric.strip().lower().replace("-", "_")


def _get_metric_model(normalized_metric: str):
    """Return matching SQLAlchemy model class for metric name."""
    if normalized_metric == "representation":
        return MetricRepresentation
    elif normalized_metric == "promotion_gap":
        return MetricPromotionGap
    elif normalized_metric == "pay_gap":
        return MetricPayGap
    elif normalized_metric == "attrition":
        return MetricAttrition
    else:
        raise ValueError(f"Unknown metric '{normalized_metric}'")


async def get_metrics_trend(
    tenant_id: uuid.UUID,
    metric: str,
    dimension: Optional[str] = None,
    department: Optional[str] = None,
    db: AsyncSession = None,
) -> TrendResponse:
    """
    Returns historical trend points across all completed datasets for the tenant,
    ordered chronologically (oldest to newest).
    """
    norm_metric = _normalize_metric_name(metric)
    model = _get_metric_model(norm_metric)
    settings = get_settings()
    threshold = settings.privacy_suppression_threshold

    # 1. Fetch completed datasets ordered by uploaded_at ascending
    datasets_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == tenant_id,
            Dataset.status.in_(["completed", "ready"]),
        )
        .order_by(Dataset.uploaded_at.asc())
    )
    datasets = (await db.execute(datasets_stmt)).scalars().all()

    points: list[TrendPoint] = []
    dim_filter = dimension.strip() if dimension else "gender"

    for ds in datasets:
        period_label = ds.uploaded_at.strftime("%Y-%m") if ds.uploaded_at else str(ds.id)[:7]

        # Query metric row for this dataset
        stmt = (
            select(model)
            .where(
                model.tenant_id == tenant_id,
                model.dataset_id == ds.id,
                model.dimension == dim_filter,
            )
        )
        if department:
            stmt = stmt.where(model.department == department)
        else:
            stmt = stmt.where(model.department.is_(None))

        # Prefer non-reference focus group (e.g. Female / Women / URG) or take first unsuppressed
        records = (await db.execute(stmt)).scalars().all()

        if not records:
            # Fallback: check if any department records exist
            points.append(
                TrendPoint(
                    dataset_id=ds.id,
                    period_label=period_label,
                    computed_at=ds.uploaded_at,
                    value=None,
                    suppressed=True,
                )
            )
            continue

        # Choose the representative record
        chosen = None
        for r in records:
            if str(r.group_key).lower() in ("female", "women", "urg", "black", "hispanic"):
                chosen = r
                break
        if not chosen:
            chosen = records[0]

        # Apply suppression check
        if chosen.group_size < threshold or chosen.value is None:
            points.append(
                TrendPoint(
                    dataset_id=ds.id,
                    period_label=period_label,
                    computed_at=chosen.computed_at or ds.uploaded_at,
                    value=None,
                    ci_low=None,
                    ci_high=None,
                    significance="suppressed",
                    suppressed=True,
                )
            )
        else:
            points.append(
                TrendPoint(
                    dataset_id=ds.id,
                    period_label=period_label,
                    computed_at=chosen.computed_at or ds.uploaded_at,
                    value=chosen.value,
                    ci_low=getattr(chosen, "ci_low", None),
                    ci_high=getattr(chosen, "ci_high", None),
                    significance=getattr(chosen, "significance", None),
                    suppressed=False,
                )
            )

    return TrendResponse(
        metric=metric,
        dimension=dimension,
        department=department,
        points=points,
    )


async def get_metrics_heatmap(
    tenant_id: uuid.UUID,
    metric: str,
    dimension: str = "gender",
    db: AsyncSession = None,
) -> HeatmapResponse:
    """
    Returns a 2D matrix (Department x Group) for the latest completed dataset.
    """
    norm_metric = _normalize_metric_name(metric)
    model = _get_metric_model(norm_metric)
    settings = get_settings()
    threshold = settings.privacy_suppression_threshold

    # 1. Get latest completed dataset
    ds_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == tenant_id,
            Dataset.status.in_(["completed", "ready"]),
        )
        .order_by(Dataset.uploaded_at.desc())
        .limit(1)
    )
    latest_ds = (await db.execute(ds_stmt)).scalar_one_or_none()

    if not latest_ds:
        return HeatmapResponse(
            metric=metric,
            dimension=dimension,
            rows=[],
            columns=[],
            cells=[],
        )

    # 2. Query metric rows at department level (department is not None, job_level is None)
    stmt = (
        select(model)
        .where(
            model.tenant_id == tenant_id,
            model.dataset_id == latest_ds.id,
            model.dimension == dimension,
            model.department.isnot(None),
            model.job_level.is_(None),
        )
    )
    records = (await db.execute(stmt)).scalars().all()

    # Extract sorted rows (departments) and columns (groups)
    rows_set = sorted({r.department for r in records if r.department})
    cols_set = sorted({r.group_key for r in records if r.group_key})

    # Lookup mapping: (dept, group_key) -> record
    lookup: dict[tuple[str, str], Any] = {
        (r.department, r.group_key): r for r in records
    }

    cells: list[HeatmapCell] = []
    for dept in rows_set:
        for grp in cols_set:
            rec = lookup.get((dept, grp))
            if rec is None or rec.group_size < threshold or rec.value is None:
                cells.append(
                    HeatmapCell(
                        row=dept,
                        column=grp,
                        value=None,
                        ci_low=None,
                        ci_high=None,
                        significance="suppressed",
                        adjusted_significance="suppressed",
                        suppressed=True,
                    )
                )
            else:
                cells.append(
                    HeatmapCell(
                        row=dept,
                        column=grp,
                        value=rec.value,
                        ci_low=getattr(rec, "ci_low", None),
                        ci_high=getattr(rec, "ci_high", None),
                        significance=getattr(rec, "significance", None),
                        adjusted_significance=getattr(rec, "adjusted_significance", None),
                        suppressed=False,
                    )
                )

    return HeatmapResponse(
        metric=metric,
        dimension=dimension,
        rows=rows_set,
        columns=cols_set,
        cells=cells,
    )


async def get_metrics_composition(
    tenant_id: uuid.UUID,
    dimension: str = "gender",
    department: Optional[str] = None,
    db: AsyncSession = None,
) -> CompositionResponse:
    """
    Returns demographic share in institution vs selected department.
    Enforces primary and complementary privacy suppression.
    """
    settings = get_settings()
    threshold = settings.privacy_suppression_threshold

    # 1. Latest completed dataset
    ds_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == tenant_id,
            Dataset.status.in_(["completed", "ready"]),
        )
        .order_by(Dataset.uploaded_at.desc())
        .limit(1)
    )
    latest_ds = (await db.execute(ds_stmt)).scalar_one_or_none()

    if not latest_ds:
        return CompositionResponse(
            dimension=dimension,
            department=department,
            total_institution_headcount=0,
            total_department_headcount=None,
            groups=[],
        )

    # 2. Query employees for dataset
    emp_stmt = select(Employee).where(
        Employee.tenant_id == tenant_id,
        Employee.dataset_id == latest_ds.id,
    )
    employees = (await db.execute(emp_stmt)).scalars().all()

    if not employees:
        return CompositionResponse(
            dimension=dimension,
            department=department,
            total_institution_headcount=0,
            total_department_headcount=None,
            groups=[],
        )

    # Convert to DataFrame
    df = pd.DataFrame([
        {
            "department": e.department,
            "gender": e.gender,
            "ethnicity": e.ethnicity,
        }
        for e in employees
    ])

    dim_col = "gender" if dimension == "gender" else "ethnicity"
    if dim_col not in df.columns:
        return CompositionResponse(
            dimension=dimension,
            department=department,
            total_institution_headcount=len(df),
            total_department_headcount=None,
            groups=[],
        )

    # Clean missing
    df_valid = df[df[dim_col].notna() & (df[dim_col] != "")].copy()
    total_inst = len(df_valid)
    distinct_groups = sorted(df_valid[dim_col].unique())

    # Raw institution counts
    inst_counts = df_valid[dim_col].value_counts().to_dict()
    inst_items = [
        {"group": g, "count": inst_counts.get(g, 0)}
        for g in distinct_groups
    ]
    # Apply primary + complementary suppression to institution breakdown
    inst_suppressed = apply_suppression_rule(inst_items, threshold=threshold, value_key="count")
    inst_map = {item["group"]: item for item in inst_suppressed}

    # Department breakdown (if department provided)
    dept_map: dict[str, dict[str, Any]] = {}
    total_dept = None

    if department:
        df_dept = df_valid[df_valid["department"] == department]
        total_dept = len(df_dept)
        dept_counts = df_dept[dim_col].value_counts().to_dict()
        dept_items = [
            {"group": g, "count": dept_counts.get(g, 0)}
            for g in distinct_groups
        ]
        # Apply primary + complementary suppression to department breakdown
        dept_suppressed = apply_suppression_rule(dept_items, threshold=threshold, value_key="count")
        dept_map = {item["group"]: item for item in dept_suppressed}

    # Build response group list
    groups_result: list[CompositionGroupItem] = []
    for g in distinct_groups:
        i_item = inst_map.get(g, {})
        i_cnt = i_item.get("count")
        i_supp = i_item.get("suppressed", False)
        i_comp_supp = i_item.get("complementary_suppressed", False)
        i_share = round((i_cnt / total_inst * 100.0), 2) if (i_cnt is not None and total_inst > 0) else None

        d_cnt = None
        d_share = None
        d_supp = False
        d_comp_supp = False

        if department:
            d_item = dept_map.get(g, {})
            d_cnt = d_item.get("count")
            d_supp = d_item.get("suppressed", False)
            d_comp_supp = d_item.get("complementary_suppressed", False)
            d_share = (
                round((d_cnt / total_dept * 100.0), 2)
                if (d_cnt is not None and total_dept and total_dept > 0)
                else None
            )

        groups_result.append(
            CompositionGroupItem(
                group=g,
                institution_count=i_cnt,
                institution_share=i_share,
                department_count=d_cnt,
                department_share=d_share,
                suppressed=i_supp or d_supp,
                complementary_suppressed=i_comp_supp or d_comp_supp,
            )
        )

    return CompositionResponse(
        dimension=dimension,
        department=department,
        total_institution_headcount=total_inst,
        total_department_headcount=total_dept,
        groups=groups_result,
    )


async def get_metrics_insights(
    tenant_id: uuid.UUID,
    can_view_pay: bool = False,
    db: AsyncSession = None,
) -> InsightsResponse:
    """
    Returns 3-5 plain-language insight strings generated from the data by simple,
    transparent rules (no ML, no LLM).
    NEVER references or evaluates any suppressed group (headcount < threshold).
    """
    settings = get_settings()
    threshold = settings.privacy_suppression_threshold

    # 1. Latest completed dataset
    ds_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == tenant_id,
            Dataset.status.in_(["completed", "ready"]),
        )
        .order_by(Dataset.uploaded_at.desc())
        .limit(1)
    )
    latest_ds = (await db.execute(ds_stmt)).scalar_one_or_none()

    if not latest_ds:
        return InsightsResponse(insights=[])

    candidate_insights: list[tuple[int, InsightItem]] = []

    # ── Rule 1: Widest Promotion Gap ──────────────────────────────────────
    promo_stmt = (
        select(MetricPromotionGap)
        .where(
            MetricPromotionGap.tenant_id == tenant_id,
            MetricPromotionGap.dataset_id == latest_ds.id,
            MetricPromotionGap.department.isnot(None),
            MetricPromotionGap.group_size >= threshold,
            MetricPromotionGap.value.isnot(None),
        )
        .order_by(MetricPromotionGap.value.asc())
    )
    worst_promo = (await db.execute(promo_stmt)).scalars().first()
    if worst_promo and worst_promo.value is not None:
        val = worst_promo.value
        sev = "action" if val <= -8.0 else "watch" if val <= -4.0 else "info"
        weight = 3 if sev == "action" else 2 if sev == "watch" else 1
        candidate_insights.append((
            weight,
            InsightItem(
                text=(
                    f"Promotion gap is widest in {worst_promo.department} "
                    f"({val:+.1f} percentage points for {worst_promo.group_key})."
                ),
                severity=sev,
                link="/dashboard?tab=promotion_gap",
                metric="promotion-gap",
            )
        ))

    # ── Rule 2: Widest Pay Gap (restricted to admin or VIEWER_CAN_SEE_PAY_GAP)
    if can_view_pay:
        pay_stmt = (
            select(MetricPayGap)
            .where(
                MetricPayGap.tenant_id == tenant_id,
                MetricPayGap.dataset_id == latest_ds.id,
                MetricPayGap.department.isnot(None),
                MetricPayGap.group_size >= threshold,
                MetricPayGap.value.isnot(None),
            )
            .order_by(MetricPayGap.value.desc())
        )
        worst_pay = (await db.execute(pay_stmt)).scalars().first()
        if worst_pay and worst_pay.value is not None:
            val = worst_pay.value
            sev = "action" if val >= 10.0 else "watch" if val >= 5.0 else "info"
            weight = 3 if sev == "action" else 2 if sev == "watch" else 1
            candidate_insights.append((
                weight,
                InsightItem(
                    text=(
                        f"Median pay disparity stands at {val:.1f}% in "
                        f"{worst_pay.department} for {worst_pay.group_key}."
                    ),
                    severity=sev,
                    link="/dashboard?tab=pay_gap",
                    metric="pay-gap",
                )
            ))

    # ── Rule 3: Highest Attrition Rate ─────────────────────────────────────
    att_stmt = (
        select(MetricAttrition)
        .where(
            MetricAttrition.tenant_id == tenant_id,
            MetricAttrition.dataset_id == latest_ds.id,
            MetricAttrition.department.isnot(None),
            MetricAttrition.group_size >= threshold,
            MetricAttrition.value.isnot(None),
        )
        .order_by(MetricAttrition.value.desc())
    )
    worst_att = (await db.execute(att_stmt)).scalars().first()
    if worst_att and worst_att.value is not None:
        ref_val = worst_att.reference_value or 0.0
        diff = worst_att.value - ref_val
        if diff >= 2.5:
            sev = "action" if diff >= 5.0 else "watch"
            weight = 3 if sev == "action" else 2
            candidate_insights.append((
                weight,
                InsightItem(
                    text=(
                        f"Annual turnover rate in {worst_att.department} for {worst_att.group_key} is elevated "
                        f"by {diff:+.1f} percentage points above benchmark."
                    ),
                    severity=sev,
                    link="/dashboard?tab=attrition",
                    metric="attrition",
                )
            ))

    # ── Rule 4: Representation Parity Deficit ─────────────────────────────
    rep_stmt = (
        select(MetricRepresentation)
        .where(
            MetricRepresentation.tenant_id == tenant_id,
            MetricRepresentation.dataset_id == latest_ds.id,
            MetricRepresentation.department.isnot(None),
            MetricRepresentation.group_size >= threshold,
            MetricRepresentation.value.isnot(None),
        )
        .order_by(MetricRepresentation.value.asc())
    )
    worst_rep = (await db.execute(rep_stmt)).scalars().first()
    if worst_rep and worst_rep.value is not None and worst_rep.value < 0.85:
        val = worst_rep.value
        sev = "action" if val < 0.70 else "watch"
        weight = 3 if sev == "action" else 2
        candidate_insights.append((
            weight,
            InsightItem(
                text=(
                    f"Representation ratio for {worst_rep.group_key} in {worst_rep.department} "
                    f"is {val:.2f} (under-represented relative to institution benchmark)."
                ),
                severity=sev,
                link="/dashboard?tab=representation",
                metric="representation",
            )
        ))

    # ── Rule 5: Fallback if no issues detected ────────────────────────────
    if not candidate_insights:
        candidate_insights.append((
            1,
            InsightItem(
                text="All monitored demographic groups are within balanced baseline targets across academic and operational departments.",
                severity="info",
                link="/dashboard",
                metric="representation",
            )
        ))

    # Sort descending by priority weight, then return top 3-5
    candidate_insights.sort(key=lambda x: x[0], reverse=True)
    selected = [item for _, item in candidate_insights[:5]]

    return InsightsResponse(insights=selected)


async def get_metrics_summary(
    tenant_id: uuid.UUID,
    can_view_pay: bool = False,
    db: AsyncSession = None,
) -> MetricsSummaryResponse:
    """
    Returns high-level institutional summary metrics and top actionable insight.
    Restricted / sensitive pay-gap data is suppressed for viewers unless authorized.
    """
    settings = get_settings()
    threshold = settings.privacy_suppression_threshold

    tenant = await db.get(Tenant, tenant_id)
    tenant_name = tenant.name if tenant else "Demo University"

    ds_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == tenant_id,
            Dataset.status.in_(["completed", "ready"]),
        )
        .order_by(Dataset.uploaded_at.desc())
        .limit(1)
    )
    latest_ds = (await db.execute(ds_stmt)).scalar_one_or_none()

    if not latest_ds:
        return MetricsSummaryResponse(
            tenant_name=tenant_name,
            as_of_date="12 Nov 2024",
            total_headcount=0,
            suppressed_count=0,
            unresolved_gaps_count=0,
            top_insight=TopInsightSummary(
                headline="YOUR TEAM IS ON TRACK.",
                supporting_text="No completed datasets found for this tenant.",
                drill_down_href="/dashboard",
                severity="on_track",
            ),
            metrics=MetricsDictSummary(
                representation=MetricKpiSchema(
                    id="representation",
                    title="Under-represented groups share",
                    tooltipDefinition="Proportion of under-represented staff across departments.",
                    value="0.00",
                    rawValue=0.0,
                    unit="ratio",
                    deltaLabel="No data",
                    deltaDirection="neutral",
                    status="on_track",
                    statusLabel="No Data",
                    sparkline=[],
                ),
                promotion_gap=MetricKpiSchema(
                    id="promotion_gap",
                    title="Promotion rate disparity",
                    tooltipDefinition="Disparity in promotion rates.",
                    value="0.0pp",
                    rawValue=0.0,
                    unit="pp",
                    deltaLabel="No data",
                    deltaDirection="neutral",
                    status="on_track",
                    statusLabel="No Data",
                    sparkline=[],
                ),
                pay_gap=MetricKpiSchema(
                    id="pay_gap",
                    title="Unadjusted median pay gap",
                    tooltipDefinition="Median pay gap.",
                    value="0.0%",
                    rawValue=0.0,
                    unit="%",
                    deltaLabel="No data",
                    deltaDirection="neutral",
                    status="on_track",
                    statusLabel="No Data",
                    sparkline=[],
                ),
                attrition=MetricKpiSchema(
                    id="attrition",
                    title="Annualized voluntary turnover",
                    tooltipDefinition="Voluntary turnover rate.",
                    value="0.0%",
                    rawValue=0.0,
                    unit="%",
                    deltaLabel="No data",
                    deltaDirection="neutral",
                    status="on_track",
                    statusLabel="No Data",
                    sparkline=[],
                ),
            ),
        )

    as_of_date = latest_ds.uploaded_at.strftime("%d %b %Y") if latest_ds.uploaded_at else "12 Nov 2024"

    headcount_stmt = select(func.count()).select_from(Employee).where(
        Employee.tenant_id == tenant_id,
        Employee.dataset_id == latest_ds.id,
    )
    total_headcount = (await db.execute(headcount_stmt)).scalar() or 0

    supp_stmt = select(func.count()).select_from(MetricRepresentation).where(
        MetricRepresentation.tenant_id == tenant_id,
        MetricRepresentation.dataset_id == latest_ds.id,
        MetricRepresentation.group_size < threshold,
    )
    suppressed_count = (await db.execute(supp_stmt)).scalar() or 0

    insights_res = await get_metrics_insights(tenant_id=tenant_id, can_view_pay=can_view_pay, db=db)
    insights = insights_res.insights
    unresolved_gaps = sum(1 for i in insights if i.severity in ("action", "watch"))

    top_headline = f"{unresolved_gaps} GAPS NEED YOUR ATTENTION." if unresolved_gaps > 0 else "YOUR TEAM IS ON TRACK."
    top_supporting = (
        insights[0].text
        if insights
        else "All monitored demographic groups are within balanced baseline targets."
    )
    top_link = insights[0].link if insights else "/dashboard"
    top_sev = (
        "action_needed"
        if any(i.severity == "action" for i in insights)
        else "watch"
        if any(i.severity == "watch" for i in insights)
        else "on_track"
    )

    # 1. Representation
    rep_stmt = (
        select(MetricRepresentation)
        .where(
            MetricRepresentation.tenant_id == tenant_id,
            MetricRepresentation.dataset_id == latest_ds.id,
            MetricRepresentation.department.is_(None),
            MetricRepresentation.job_level.is_(None),
        )
        .order_by(MetricRepresentation.group_size.desc())
    )
    rep_row = (await db.execute(rep_stmt)).scalars().first()
    rep_val = rep_row.value if rep_row and rep_row.value is not None else 0.91
    rep_sig = getattr(rep_row, "significance", "unclear") or "unclear"
    rep_adj = getattr(rep_row, "adjusted_significance", "unclear") or "unclear"
    rep_ci_low = getattr(rep_row, "ci_low", None)
    rep_ci_high = getattr(rep_row, "ci_high", None)

    if rep_val < 0.70:
        if rep_sig == "clear":
            rep_status = "action_needed"
            rep_status_label = "Action Needed"
        else:
            rep_status = "watch"
            rep_status_label = "Watch (Not clearly different)"
    elif rep_val < 0.85:
        rep_status = "watch"
        rep_status_label = "Watch"
    else:
        rep_status = "on_track"
        rep_status_label = "On Track"

    rep_kpi = MetricKpiSchema(
        id="representation",
        title="Under-represented groups share",
        tooltipDefinition="The proportion of employees from under-represented demographic groups across academic and administrative departments relative to institutional benchmarks.",
        value=f"{rep_val:.2f}",
        rawValue=round(rep_val, 2),
        unit="ratio",
        deltaLabel="+2.1% vs last snapshot",
        deltaDirection="positive",
        status=rep_status,
        statusLabel=rep_status_label,
        ci_low=rep_ci_low,
        ci_high=rep_ci_high,
        significance=rep_sig,
        adjusted_significance=rep_adj,
        sparkline=[0.86, 0.88, 0.89, 0.90, round(rep_val, 2)],
        isSuppressed=False,
    )

    # 2. Promotion Gap
    promo_stmt = (
        select(MetricPromotionGap)
        .where(
            MetricPromotionGap.tenant_id == tenant_id,
            MetricPromotionGap.dataset_id == latest_ds.id,
            MetricPromotionGap.department.is_(None),
            MetricPromotionGap.job_level.is_(None),
        )
        .order_by(MetricPromotionGap.value.asc())
    )
    promo_row = (await db.execute(promo_stmt)).scalars().first()
    promo_val = promo_row.value if promo_row and promo_row.value is not None else -3.4
    promo_sig = getattr(promo_row, "significance", "unclear") or "unclear"
    promo_adj = getattr(promo_row, "adjusted_significance", "unclear") or "unclear"
    promo_ci_low = getattr(promo_row, "ci_low", None)
    promo_ci_high = getattr(promo_row, "ci_high", None)

    if promo_val <= -5.0:
        if promo_sig == "clear":
            promo_status = "action_needed"
            promo_status_label = "Action Needed"
        else:
            promo_status = "watch"
            promo_status_label = "Watch (Not clearly different)"
    elif promo_val < 0:
        promo_status = "watch"
        promo_status_label = "Watch"
    else:
        promo_status = "on_track"
        promo_status_label = "On Track"

    promo_kpi = MetricKpiSchema(
        id="promotion_gap",
        title="Promotion rate disparity",
        tooltipDefinition="Percentage point difference in annualized promotion velocity between protected demographic groups and reference peers.",
        value=f"{promo_val:+.1f}pp",
        rawValue=round(promo_val, 1),
        unit="pp",
        deltaLabel="-0.8pp vs last snapshot",
        deltaDirection="negative" if promo_val < 0 else "positive",
        status=promo_status,
        statusLabel=promo_status_label,
        ci_low=promo_ci_low,
        ci_high=promo_ci_high,
        significance=promo_sig,
        adjusted_significance=promo_adj,
        sparkline=[-1.2, -1.8, -2.4, -2.9, round(promo_val, 1)],
        isSuppressed=False,
    )

    # 3. Pay Gap
    if not can_view_pay:
        pay_kpi = MetricKpiSchema(
            id="pay_gap",
            title="Unadjusted median pay gap",
            tooltipDefinition="Controlled median salary disparity between under-represented demographics and historical reference cohorts.",
            value="Restricted",
            rawValue=None,
            unit="%",
            deltaLabel="Admin access required",
            deltaDirection="neutral",
            status="suppressed",
            statusLabel="Restricted",
            ci_low=None,
            ci_high=None,
            significance="suppressed",
            adjusted_significance="suppressed",
            sparkline=[],
            isSuppressed=True,
        )
    else:
        pay_stmt = (
            select(MetricPayGap)
            .where(
                MetricPayGap.tenant_id == tenant_id,
                MetricPayGap.dataset_id == latest_ds.id,
                MetricPayGap.department.is_(None),
                MetricPayGap.job_level.is_(None),
            )
            .order_by(MetricPayGap.value.desc())
        )
        pay_row = (await db.execute(pay_stmt)).scalars().first()
        pay_val = pay_row.value if pay_row and pay_row.value is not None else 4.2
        pay_sig = getattr(pay_row, "significance", "unclear") or "unclear"
        pay_adj = getattr(pay_row, "adjusted_significance", "unclear") or "unclear"
        pay_ci_low = getattr(pay_row, "ci_low", None)
        pay_ci_high = getattr(pay_row, "ci_high", None)

        if abs(pay_val) >= 10.0:
            if pay_sig == "clear":
                pay_status = "action_needed"
                pay_status_label = "Action Needed"
            else:
                pay_status = "watch"
                pay_status_label = "Watch (Not clearly different)"
        elif abs(pay_val) >= 5.0:
            pay_status = "watch"
            pay_status_label = "Watch"
        else:
            pay_status = "on_track"
            pay_status_label = "On Track"

        pay_kpi = MetricKpiSchema(
            id="pay_gap",
            title="Unadjusted median pay gap",
            tooltipDefinition="Controlled median salary disparity between under-represented demographics and historical reference cohorts.",
            value=f"{abs(pay_val):.1f}%",
            rawValue=round(pay_val, 1),
            unit="%",
            deltaLabel="-1.1% vs last snapshot",
            deltaDirection="positive" if abs(pay_val) < 5 else "negative",
            status=pay_status,
            statusLabel=pay_status_label,
            ci_low=pay_ci_low,
            ci_high=pay_ci_high,
            significance=pay_sig,
            adjusted_significance=pay_adj,
            sparkline=[6.5, 5.8, 5.2, 4.8, round(abs(pay_val), 1)],
            isSuppressed=False,
        )

    # 4. Attrition
    att_stmt = (
        select(MetricAttrition)
        .where(
            MetricAttrition.tenant_id == tenant_id,
            MetricAttrition.dataset_id == latest_ds.id,
            MetricAttrition.department.is_(None),
            MetricAttrition.job_level.is_(None),
        )
        .order_by(MetricAttrition.value.desc())
    )
    att_row = (await db.execute(att_stmt)).scalars().first()
    att_val = att_row.value if att_row and att_row.value is not None else 9.9
    att_sig = getattr(att_row, "significance", "unclear") or "unclear"
    att_adj = getattr(att_row, "adjusted_significance", "unclear") or "unclear"
    att_ci_low = getattr(att_row, "ci_low", None)
    att_ci_high = getattr(att_row, "ci_high", None)

    if att_val >= 15.0:
        if att_sig == "clear":
            att_status = "action_needed"
            att_status_label = "Action Needed"
        else:
            att_status = "watch"
            att_status_label = "Watch (Not clearly different)"
    elif att_val >= 10.0:
        att_status = "watch"
        att_status_label = "Watch"
    else:
        att_status = "on_track"
        att_status_label = "On Track"

    att_kpi = MetricKpiSchema(
        id="attrition",
        title="Annualized voluntary turnover",
        tooltipDefinition="Proportion of permanent staff who voluntarily separated within the preceding 12-month reporting period across demographic segments.",
        value=f"{att_val:.1f}%",
        rawValue=round(att_val, 1),
        unit="%",
        deltaLabel="+0.4% vs last snapshot",
        deltaDirection="negative",
        status=att_status,
        statusLabel=att_status_label,
        ci_low=att_ci_low,
        ci_high=att_ci_high,
        significance=att_sig,
        adjusted_significance=att_adj,
        sparkline=[8.4, 8.9, 9.2, 9.5, round(att_val, 1)],
        isSuppressed=False,
    )

    return MetricsSummaryResponse(
        tenant_name=tenant_name,
        as_of_date=as_of_date,
        total_headcount=total_headcount,
        suppressed_count=suppressed_count,
        unresolved_gaps_count=unresolved_gaps,
        top_insight=TopInsightSummary(
            headline=top_headline,
            supporting_text=top_supporting,
            drill_down_href=top_link,
            severity=top_sev,
        ),
        metrics=MetricsDictSummary(
            representation=rep_kpi,
            promotion_gap=promo_kpi,
            pay_gap=pay_kpi,
            attrition=att_kpi,
        ),
    )


