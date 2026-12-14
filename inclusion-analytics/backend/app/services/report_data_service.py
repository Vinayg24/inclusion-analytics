"""
Report Data Aggregation Service — gathers sanitized, aggregate-only institutional metrics,
confidence assessments, decomposition (when available), benchmarks (when available), alerts,
and methodology metadata strictly via the shared service layer and privacy rules.

Privacy Invariant:
- Zero individual employee identifiers, names, or salaries are ever returned.
- Demographic cells below PRIVACY_SUPPRESSION_THRESHOLD (k < 5) are excluded everywhere.
- Data Protection section reports HOW MANY subgroups were suppressed, NEVER WHICH ones.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Set
import uuid

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.alert import Alert
from app.models.dataset import Dataset
from app.models.dataset_source import DatasetSource
from app.models.employee import Employee
from app.models.metric import (
    MetricAttrition,
    MetricPayGap,
    MetricPromotionGap,
    MetricRepresentation,
)
from app.models.tenant import Tenant
from app.services.benchmark_service import compare_tenant_to_benchmark
from app.services.decomposition_service import (
    APPROVED_DEFAULT_COVARIATES,
    InsufficientDataError,
    compute_decomposition,
)
from app.services.metrics_query_service import (
    get_metrics_composition,
    get_metrics_insights,
    get_metrics_summary,
)

logger = logging.getLogger(__name__)


@dataclass
class ReportKPIItem:
    id: str
    title: str
    value: str
    raw_value: Optional[float]
    unit: str
    status_label: str
    ci_statement: str
    distinction_statement: str
    adjusted_note: str
    definition: str


@dataclass
class ReportChartAsset:
    id: str
    title: str
    png_bytes: bytes
    alt_text: str
    caption: str


@dataclass
class ReportDataBundle:
    report_title: str
    institution_name: str
    period_label: str
    generated_at_iso: str
    generated_at_display: str
    as_of_date: str
    dataset_id: str
    dataset_filename: str
    data_provenance: str
    provenance_details: Optional[Dict[str, str]]
    total_headcount: int
    privacy_threshold: int
    suppressed_groups_count: int
    sections_included: List[str]
    executive_summary_paragraphs: List[str]
    kpis: List[ReportKPIItem]
    composition_rows: List[Dict[str, Any]]
    suppressed_group_keys: Set[str]
    decomposition: Optional[Dict[str, Any]]
    benchmark: Optional[Dict[str, Any]]
    alerts_summary: Dict[str, Any]
    ml_fairness_notes: List[str]
    methodology_notes: List[Dict[str, str]]
    limitations: List[str]
    disclaimer: str
    charts: List[ReportChartAsset] = field(default_factory=list)


def _format_kpi_confidence(
    significance: Optional[str],
    adjusted_significance: Optional[str],
    ci_low: Optional[float],
    ci_high: Optional[float],
    unit: str,
    is_suppressed: bool,
) -> tuple[str, str, str]:
    """Generate plain-language statistical uncertainty and distinction statements."""
    if is_suppressed or significance == "suppressed":
        return (
            "Suppressed (< 5 individuals)",
            "Value hidden to protect individual confidentiality.",
            "N/A",
        )

    suffix = "" if unit == "ratio" else unit
    if ci_low is not None and ci_high is not None:
        ci_str = f"95% bootstrap CI: [{ci_low:.2f}{suffix}, {ci_high:.2f}{suffix}]"
    else:
        ci_str = "95% confidence interval unavailable (sample below stability floor)"

    if significance == "clear":
        distinction = "Clearly different from parity (95% confidence interval excludes no-gap baseline)."
    elif significance == "insufficient_data":
        distinction = "Insufficient data for stable interval estimate (treated as exploratory only)."
    else:
        distinction = "Not clearly different from parity within statistical sampling uncertainty."

    if adjusted_significance == "clear":
        adj_note = "Remains distinct after Benjamini-Hochberg false discovery rate adjustment."
    elif adjusted_significance == "insufficient_data":
        adj_note = "Insufficient sample size for multi-comparison adjustment."
    else:
        adj_note = "Not distinguishable after Benjamini-Hochberg false discovery rate screening."

    return ci_str, distinction, adj_note


async def gather_report_data(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    dataset_id: Optional[uuid.UUID],
    period_label: str,
    sections: List[str],
) -> ReportDataBundle:
    """
    Collects all aggregate metrics, uncertainty classifications, composition,
    optional decomposition & benchmark comparisons, alerts, and data protection counts
    using existing service layer functions.
    """
    settings = get_settings()
    threshold = settings.privacy_suppression_threshold

    tenant = await db.get(Tenant, tenant_id)
    if not tenant:
        raise ValueError("Institution tenant record not found.")

    # Resolve dataset
    if dataset_id:
        ds_stmt = select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.tenant_id == tenant_id,
            Dataset.status.in_(["completed", "ready"]),
        )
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
        raise ValueError(
            "No completed dataset snapshot is available for this institution to generate a report."
        )

    # Fetch dataset source / provenance info
    src_stmt = select(DatasetSource).where(DatasetSource.dataset_id == dataset.id)
    source = (await db.execute(src_stmt)).scalar_one_or_none()
    provenance = dataset.data_provenance or "tenant_internal"
    provenance_details = None
    capabilities: Dict[str, Any] = {}
    if source:
        capabilities = source.capabilities or {}
        provenance_details = {
            "source_name": source.source_name,
            "source_version": source.source_version,
            "licence": source.licence,
            "attribution_text": source.attribution_text,
        }

    now_utc = datetime.now(timezone.utc)
    as_of_date = dataset.uploaded_at.strftime("%Y-%m-%d") if dataset.uploaded_at else now_utc.strftime("%Y-%m-%d")

    # 1. Core Summary (4 KPIs + Insights via shared service layer)
    summary = await get_metrics_summary(
        tenant_id=tenant_id,
        can_view_pay=True,  # Reports are strictly Admin-only
        db=db,
    )
    insights_res = await get_metrics_insights(
        tenant_id=tenant_id,
        can_view_pay=True,
        db=db,
    )

    # Count suppressed demographic cells across all metric tables (HOW MANY, never WHICH)
    suppressed_count_total = 0
    suppressed_group_keys: Set[str] = set()
    for metric_cls in (MetricRepresentation, MetricPromotionGap, MetricPayGap, MetricAttrition):
        s_stmt = select(
            metric_cls.group_key,
            metric_cls.group_size,
            metric_cls.significance,
            metric_cls.details,
        ).where(
            metric_cls.tenant_id == tenant_id,
            metric_cls.dataset_id == dataset.id,
        )
        rows = (await db.execute(s_stmt)).all()
        for gk, gs, sig, det in rows:
            is_sup = (
                sig == "suppressed"
                or (gs is not None and gs < threshold)
                or (isinstance(det, dict) and det.get("status") == "suppressed")
            )
            if is_sup:
                suppressed_count_total += 1
                if gk:
                    suppressed_group_keys.add(str(gk).lower())

    # 2. Composition (non-suppressed rows only)
    composition = await get_metrics_composition(
        tenant_id=tenant_id,
        dimension="gender",
        department=None,
        db=db,
    )
    comp_ethnicity = await get_metrics_composition(
        tenant_id=tenant_id,
        dimension="ethnicity",
        department=None,
        db=db,
    )

    safe_comp_rows: List[Dict[str, Any]] = []
    for dim_name, comp_obj in (("Gender", composition), ("Ethnicity", comp_ethnicity)):
        for g in comp_obj.groups:
            if (
                g.suppressed
                or g.complementary_suppressed
                or (g.institution_count is not None and g.institution_count < threshold)
                or g.institution_share is None
            ):
                suppressed_group_keys.add(g.group.lower())
                continue
            safe_comp_rows.append(
                {
                    "dimension": dim_name,
                    "group": g.group,
                    "headcount": g.institution_count,
                    "share_pct": round(float(g.institution_share), 1),
                }
            )

    # 3. Build structured 4 KPIs with confidence statements
    kpi_objects = [
        summary.metrics.representation,
        summary.metrics.promotion_gap,
        summary.metrics.pay_gap,
        summary.metrics.attrition,
    ]
    kpis: List[ReportKPIItem] = []
    for k in kpi_objects:
        ci_str, dist_str, adj_str = _format_kpi_confidence(
            significance=k.significance,
            adjusted_significance=k.adjusted_significance,
            ci_low=k.ci_low,
            ci_high=k.ci_high,
            unit=k.unit,
            is_suppressed=k.isSuppressed,
        )
        # Apply capability context if public survey disables longitudinal metrics
        if provenance == "public_survey" and k.id in ("promotion_gap", "attrition"):
            dist_str = "Not applicable for cross-sectional survey snapshots without longitudinal tracking."
            ci_str = "N/A (cross-sectional provenance)"
            adj_str = "Gated by dataset capabilities."

        kpis.append(
            ReportKPIItem(
                id=k.id,
                title=k.title,
                value="[SUPPRESSED]" if k.isSuppressed else k.value,
                raw_value=None if k.isSuppressed else k.rawValue,
                unit=k.unit,
                status_label=k.statusLabel,
                ci_statement=ci_str,
                distinction_statement=dist_str,
                adjusted_note=adj_str,
                definition=k.tooltipDefinition,
            )
        )

    # 4. Executive Summary in plain language (never references suppressed keys)
    exec_paragraphs: List[str] = [
        f"This Inclusion Report summarizes workforce representation, mobility, compensation, and retention metrics "
        f"for {tenant.name} covering reporting period '{period_label}' (dataset snapshot dated {as_of_date}, "
        f"N = {summary.total_headcount:,} records, provenance: {provenance})."
    ]
    if provenance == "synthetic_demo":
        exec_paragraphs.append(
            "NOTICE: This report is generated from synthetic demonstration data provisioned for platform evaluation "
            "and does not reflect live personnel records."
        )
    elif provenance == "public_survey":
        exec_paragraphs.append(
            "NOTICE: This report analyzes an external cross-sectional public survey benchmark dataset. "
            "Longitudinal promotion, attrition, and ML risk modules are disabled under dataset capability gating."
        )

    safe_insight_texts: List[str] = []
    for ins in insights_res.insights:
        lower_txt = ins.text.lower()
        # Extra defense-in-depth: skip any insight that even accidentally contains a suppressed key
        if any(sk in lower_txt for sk in suppressed_group_keys if len(sk) > 2):
            continue
        safe_insight_texts.append(ins.text)

    if safe_insight_texts:
        exec_paragraphs.append("Key aggregate observations: " + " ".join(safe_insight_texts[:3]))
    else:
        exec_paragraphs.append(
            "All monitored demographic cohorts with sufficient statistical support remain within baseline thresholds."
        )

    if suppressed_count_total > 0:
        exec_paragraphs.append(
            f"Privacy Protection Note: {suppressed_count_total} small demographic cells/subgroups fell below the "
            f"minimum privacy threshold (k < {threshold}) and were withheld from breakdowns and charts."
        )

    # 5. Pay-Gap Decomposition (when requested & available)
    decomposition_data: Optional[Dict[str, Any]] = None
    if "decomposition" in sections and capabilities.get("can_calculate_decomposition", True) and capabilities.get("can_calculate_pay_gap", True):
        try:
            emp_stmt = select(
                Employee.gender,
                Employee.ethnicity,
                Employee.department,
                Employee.job_level,
                Employee.tenure,
                Employee.salary,
            ).where(
                Employee.tenant_id == tenant_id,
                Employee.dataset_id == dataset.id,
                Employee.salary.isnot(None),
            )
            emp_rows = (await db.execute(emp_stmt)).all()
            if len(emp_rows) >= 60:
                df_decomp = pd.DataFrame(
                    [
                        {
                            "gender": r[0],
                            "ethnicity": r[1],
                            "department": r[2],
                            "job_level": r[3],
                            "tenure": r[4],
                            "salary": float(r[5]) if r[5] is not None else None,
                        }
                        for r in emp_rows
                    ]
                )
                genders = df_decomp["gender"].dropna().value_counts()
                if "Female" in genders and "Male" in genders and genders["Female"] >= 30 and genders["Male"] >= 30:
                    res = compute_decomposition(
                        employees_df=df_decomp,
                        focal_filter=df_decomp["gender"] == "Female",
                        ref_filter=df_decomp["gender"] == "Male",
                        covariates=APPROVED_DEFAULT_COVARIATES,
                        n_boot=250,
                        seed=42,
                    )
                    if res.get("status") == "available":
                        decomposition_data = {
                            "dimension": "Gender (Female vs Male)",
                            "total_gap_percent": res["total_gap_percent"],
                            "ci_low": res["ci_low"],
                            "ci_high": res["ci_high"],
                            "explained_pct": res["explained"]["percent_of_gap"],
                            "explained_ci": [res["explained"]["ci_low"], res["explained"]["ci_high"]],
                            "unexplained_pct": res["unexplained"]["percent_of_gap"],
                            "unexplained_ci": [res["unexplained"]["ci_low"], res["unexplained"]["ci_high"]],
                            "factors": res["explained"]["factors"],
                            "summary_sentence": res["summary_sentence"],
                            "limitation_disclaimer": res["limitation_disclaimer"],
                            "covariates_used": res["covariates_used"],
                        }
        except InsufficientDataError:
            decomposition_data = None
        except Exception as exc:
            logger.warning("Optional decomposition skipped in report: %s", exc)
            decomposition_data = None

    # 6. UK Benchmark Comparison (when requested & available)
    benchmark_data: Optional[Dict[str, Any]] = None
    if "benchmarks" in sections and capabilities.get("can_calculate_pay_gap", True):
        try:
            comp = await compare_tenant_to_benchmark(
                db=db,
                tenant_id=tenant_id,
                dataset_id=dataset.id,
            )
            if comp.benchmark_status == "ok" and comp.benchmark_percentiles:
                benchmark_data = {
                    "tenant_status": comp.tenant_status,
                    "tenant_pay_gap": comp.tenant_pay_gap if comp.tenant_status == "available" else None,
                    "measure": comp.measure,
                    "benchmark_n_employers": comp.benchmark_n_employers,
                    "percentile_band": comp.percentile_band,
                    "percentiles": comp.benchmark_percentiles.model_dump(),
                    "comparability": comp.comparability,
                    "source_licence": comp.source.licence,
                    "source_attribution": comp.source.attribution,
                }
        except Exception as exc:
            logger.warning("Optional benchmark skipped in report: %s", exc)
            benchmark_data = None

    # 7. Alert Summary (never expose suppressed cohort alert messages)
    alerts_stmt = (
        select(Alert)
        .where(Alert.tenant_id == tenant_id, Alert.dataset_id == dataset.id)
        .order_by(Alert.created_at.desc())
    )
    all_alerts = (await db.execute(alerts_stmt)).scalars().all()
    safe_alerts: List[Dict[str, Any]] = []
    status_counts = {"open": 0, "acknowledged": 0, "resolved": 0}
    severity_counts = {"action": 0, "watch": 0, "info": 0}

    for al in all_alerts:
        scope = al.scope or {}
        if scope.get("is_suppressed") or (scope.get("group_size") is not None and scope.get("group_size") < threshold):
            continue
        title_low = (al.title or "").lower()
        msg_low = (al.message or "").lower()
        if any(sk in title_low or sk in msg_low for sk in suppressed_group_keys if len(sk) > 2):
            continue

        st = (al.status or "open").lower()
        sv = (al.severity or "info").lower()
        if st in status_counts:
            status_counts[st] += 1
        if sv in severity_counts:
            severity_counts[sv] += 1

        if len(safe_alerts) < 8:
            safe_alerts.append(
                {
                    "severity": sv,
                    "status": st,
                    "title": al.title,
                    "department": scope.get("department") or "Institution-Wide",
                    "metric": al.metric,
                }
            )

    alerts_summary = {
        "total_alerts": sum(status_counts.values()),
        "by_status": status_counts,
        "by_severity": severity_counts,
        "highlights": safe_alerts,
    }

    # 8. ML & Fairness Notes (applicable only when ML is permitted)
    ml_notes: List[str] = []
    if provenance == "public_survey":
        ml_notes.append(
            "Automated attrition risk modelling and individual SHAP explanations are disabled for public survey data."
        )
    else:
        ml_notes.extend(
            [
                "Predictive retention screening excludes all protected demographic attributes (gender, ethnicity) as model features.",
                "Multiple algorithmic fairness criteria (Demographic Parity, Equalized Odds, Calibration) cannot hold simultaneously when base rates differ (Kleinberg et al., 2016).",
                "The EEOC four-fifths (80%) threshold serves solely as an exploratory screening heuristic, never as a legal determination.",
            ]
        )

    # 9. Methodology Appendix & Limitations
    methodology_notes = [
        {
            "topic": "Representation Ratio",
            "detail": "(Group Share of Unit) / (Group Share of Institution). Parity = 1.00; below 1.00 signals under-representation.",
        },
        {
            "topic": "Promotion Gap",
            "detail": "Difference in annualized promotion rate (percentage points) between focal cohort and peer reference cohort.",
        },
        {
            "topic": "Unadjusted Median Pay Gap",
            "detail": "(Median Reference Pay - Median Focal Pay) / Median Reference Pay * 100%. Uses median rather than mean to limit outlier distortion.",
        },
        {
            "topic": "Annualized Voluntary Attrition",
            "detail": "Share of cohort who voluntarily separated within the snapshot reporting cycle.",
        },
        {
            "topic": "Uncertainty & Multiple Comparisons",
            "detail": "Non-parametric bootstrap percentile 95% confidence intervals (fixed seed) with Benjamini-Hochberg False Discovery Rate control (alpha = 0.05).",
        },
        {
            "topic": "Pay-Gap Decomposition (When Included)",
            "detail": "Twofold Oaxaca-Blinder log-wage OLS regression using reference group wage coefficients across approved non-protected covariates.",
        },
    ]

    limitations = [
        "Decision-Support Only: Quantitative indicators reflect statistical patterns in historical data and do not prove causality or illegal discrimination.",
        "Correlation vs. Causation: Observed disparities may reflect unmeasured legitimate variables, macroeconomic conditions, or institutional role structures.",
        "Statistical Power: Small cohorts (n < 30) exhibit wide confidence intervals; 'not clearly different' does not establish absence of structural barriers.",
        "Privacy Floor: Subgroups with fewer than 5 individuals are suppressed alongside complementary cells; suppressed identities are never disclosed.",
    ]

    disclaimer = (
        "DECISION-SUPPORT DISCLAIMER: A decision-support tool, not a decision. "
        "Metrics reflect historical statistical associations aggregated under strict k < 5 privacy suppression. "
        "This report must never be used to automate individual employment actions."
    )

    return ReportDataBundle(
        report_title=f"{tenant.name} — Inclusion Report ({period_label})",
        institution_name=tenant.name,
        period_label=period_label,
        generated_at_iso=now_utc.isoformat(),
        generated_at_display=now_utc.strftime("%d %b %Y %H:%M UTC"),
        as_of_date=as_of_date,
        dataset_id=str(dataset.id),
        dataset_filename=dataset.filename,
        data_provenance=provenance,
        provenance_details=provenance_details,
        total_headcount=summary.total_headcount,
        privacy_threshold=threshold,
        suppressed_groups_count=suppressed_count_total,
        sections_included=sections,
        executive_summary_paragraphs=exec_paragraphs,
        kpis=kpis,
        composition_rows=safe_comp_rows,
        suppressed_group_keys=suppressed_group_keys,
        decomposition=decomposition_data,
        benchmark=benchmark_data,
        alerts_summary=alerts_summary,
        ml_fairness_notes=ml_notes,
        methodology_notes=methodology_notes,
        limitations=limitations,
        disclaimer=disclaimer,
    )
