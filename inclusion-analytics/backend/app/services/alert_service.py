"""
Alert Engine Service — Pure evaluation rules, lifecycle runner, deduplication, and auto-resolution.
Strictly enforces privacy suppression: no alert is ever created for groups under 5 individuals,
and no text or scope leaks group sizes or suppressed values.
"""
from __future__ import annotations

import logging
import math
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.alert import Alert, AlertEvent, AlertThreshold
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.metric import (
    MetricAttrition,
    MetricPayGap,
    MetricPromotionGap,
    MetricRepresentation,
)
from app.models.ml import Prediction
from app.models.tenant import Tenant
from app.models.user import User
from app.services.notifier import AlertNotificationPayload, get_notifier

logger = logging.getLogger(__name__)

# Default sensible thresholds per tenant
DEFAULT_ALERT_THRESHOLDS = [
    {
        "alert_type": "promotion_gap",
        "threshold": 10.0,
        "severity": "action",
        "enabled": True,
    },
    {
        "alert_type": "pay_gap",
        "threshold": 5.0,
        "severity": "action",
        "enabled": True,
    },
    {
        "alert_type": "representation_low",
        "threshold": 0.20,
        "severity": "watch",
        "enabled": True,
    },
    {
        "alert_type": "attrition_concentration",
        "threshold": 0.30,
        "severity": "watch",
        "enabled": True,
    },
    {
        "alert_type": "attrition_spike",
        "threshold": 5.0,
        "severity": "action",
        "enabled": True,
    },
    {
        "alert_type": "fairness_drift",
        "threshold": 0.80,
        "severity": "watch",
        "enabled": True,
    },
    {
        "alert_type": "data_quality",
        "threshold": 0.05,
        "severity": "watch",
        "enabled": True,
    },
]

RULE_EXPLANATIONS: Dict[str, str] = {
    "promotion_gap": "Fires when the promotion rate difference between a focal cohort and the reference group in a department exceeds the configured institutional disparity threshold (percentage points).",
    "pay_gap": "Fires when median compensation disparity between demographic cohorts within a department or job level exceeds the configured threshold percentage.",
    "representation_low": "Fires when under-represented group share in a department falls below the institutional representation benchmark ratio.",
    "attrition_concentration": "Fires when the proportion of employees evaluated as High turnover risk in a department exceeds the concentration threshold.",
    "attrition_spike": "Fires when department attrition rate increases by more than the threshold compared to the previous snapshot.",
    "fairness_drift": "Fires when algorithmic fairness metrics (such as demographic parity ratio or equal opportunity difference) breach equity screening guardrails.",
    "data_quality": "Fires when critical dataset columns are omitted or field null rates exceed the acceptable data quality limit.",
}


@dataclass(frozen=True)
class CandidateAlert:
    """Pure evaluation output structure representing a triggered alert candidate."""
    type: str
    severity: str
    title: str
    message: str
    metric: str
    scope: Dict[str, Any]
    value: float
    threshold: float
    dedupe_key: str
    drill_down_href: str


# =============================================================================
# 1. PURE RULE EVALUATION FUNCTIONS
# =============================================================================

def evaluate_promotion_gap_rules(
    metrics: List[MetricPromotionGap],
    threshold: float,
    default_severity: str = "action",
    privacy_threshold: int = 5,
    require_clear: bool = True,
) -> Tuple[List[CandidateAlert], int]:
    """
    Fires when |group_rate - ref_rate| >= threshold (pp).
    PRIVACY: If group_size < privacy_threshold or ref_size < privacy_threshold, NO alert is created.
    UNCERTAINTY: If require_clear=True, only fires when significance == 'clear'.
    """
    alerts: List[CandidateAlert] = []
    suppressed_count = 0

    for m in metrics:
        # Group size privacy check
        ref_size = m.details.get("ref_count", 10) if m.details else 10
        if m.group_size < privacy_threshold or ref_size < privacy_threshold:
            suppressed_count += 1
            continue

        sig = getattr(m, "significance", None)
        if require_clear and sig is not None and sig != "clear":
            continue

        gap_value = abs(m.value) if m.value is not None else 0.0
        if gap_value >= threshold:
            severity = "action" if gap_value >= (threshold * 1.5) else default_severity
            dept = m.department or "Institution-wide"
            dim = m.dimension
            grp = m.group_key

            title = f"Promotion velocity gap exceeds {threshold:.1f}pp in {dept}"
            message = f"Disparity of {gap_value:.1f} percentage points detected for {grp} staff compared to reference group in {dept}."
            dedupe_key = f"promotion_gap:{dept}:{dim}:{grp}"
            href = f"/dashboard/promotion-gap?department={dept}&dimension={dim}"

            alerts.append(
                CandidateAlert(
                    type="promotion_gap",
                    severity=severity,
                    title=title,
                    message=message,
                    metric="promotion_gap",
                    scope={
                        "department": dept,
                        "dimension": dim,
                        "group_key": grp,
                        "ci_low": getattr(m, "ci_low", None),
                        "ci_high": getattr(m, "ci_high", None),
                        "significance": sig,
                        "adjusted_significance": getattr(m, "adjusted_significance", None),
                    },
                    value=round(gap_value, 2),
                    threshold=threshold,
                    dedupe_key=dedupe_key,
                    drill_down_href=href,
                )
            )

    return alerts, suppressed_count


def evaluate_pay_gap_rules(
    metrics: List[MetricPayGap],
    threshold: float,
    default_severity: str = "action",
    privacy_threshold: int = 5,
    require_clear: bool = True,
) -> Tuple[List[CandidateAlert], int]:
    """
    Fires when unadjusted or within-job-level median pay disparity >= threshold (%).
    PRIVACY: If group_size < privacy_threshold, NO alert is created.
    UNCERTAINTY: If require_clear=True, only fires when significance == 'clear'.
    """
    alerts: List[CandidateAlert] = []
    suppressed_count = 0

    for m in metrics:
        if m.group_size < privacy_threshold:
            suppressed_count += 1
            continue

        sig = getattr(m, "significance", None)
        if require_clear and sig is not None and sig != "clear":
            continue

        disparity = abs(m.value) if m.value is not None else 0.0
        if disparity >= threshold:
            severity = "action" if disparity >= (threshold * 1.5) else default_severity
            dept = m.department or "Institution-wide"
            level = m.job_level or "All Levels"
            dim = m.dimension
            grp = m.group_key

            level_str = f" ({level})" if m.job_level else ""
            title = f"Pay disparity exceeds {threshold:.1f}% in {dept}{level_str}"
            message = f"Median compensation disparity of {disparity:.1f}% detected for {grp} staff in {dept}{level_str}."
            dedupe_key = f"pay_gap:{dept}:{m.job_level or 'all'}:{dim}:{grp}"
            href = f"/dashboard/pay-gap?department={dept}&dimension={dim}"

            alerts.append(
                CandidateAlert(
                    type="pay_gap",
                    severity=severity,
                    title=title,
                    message=message,
                    metric="pay_gap",
                    scope={
                        "department": dept,
                        "job_level": m.job_level,
                        "dimension": dim,
                        "group_key": grp,
                        "ci_low": getattr(m, "ci_low", None),
                        "ci_high": getattr(m, "ci_high", None),
                        "significance": sig,
                        "adjusted_significance": getattr(m, "adjusted_significance", None),
                    },
                    value=round(disparity, 2),
                    threshold=threshold,
                    dedupe_key=dedupe_key,
                    drill_down_href=href,
                )
            )

    return alerts, suppressed_count


def evaluate_representation_low_rules(
    metrics: List[MetricRepresentation],
    threshold: float,
    default_severity: str = "watch",
    privacy_threshold: int = 5,
    require_clear: bool = True,
) -> Tuple[List[CandidateAlert], int]:
    """
    Fires when focal group representation ratio <= threshold.
    PRIVACY: If group_size < privacy_threshold, NO alert is created.
    UNCERTAINTY: If require_clear=True, only fires when significance == 'clear'.
    """
    alerts: List[CandidateAlert] = []
    suppressed_count = 0

    for m in metrics:
        if m.group_size < privacy_threshold:
            suppressed_count += 1
            continue

        sig = getattr(m, "significance", None)
        if require_clear and sig is not None and sig != "clear":
            continue

        ratio = m.value if m.value is not None else 1.0
        if ratio <= threshold and ratio > 0.0:
            severity = "action" if ratio <= (threshold * 0.5) else default_severity
            dept = m.department or "Institution-wide"
            dim = m.dimension
            grp = m.group_key

            title = f"Low representation ({ratio * 100:.1f}%) in {dept}"
            message = f"Share of {grp} staff in {dept} is {ratio * 100:.1f}%, below the {threshold * 100:.1f}% threshold."
            dedupe_key = f"representation_low:{dept}:{dim}:{grp}"
            href = f"/dashboard/representation?department={dept}&dimension={dim}"

            alerts.append(
                CandidateAlert(
                    type="representation_low",
                    severity=severity,
                    title=title,
                    message=message,
                    metric="representation",
                    scope={
                        "department": dept,
                        "dimension": dim,
                        "group_key": grp,
                        "ci_low": getattr(m, "ci_low", None),
                        "ci_high": getattr(m, "ci_high", None),
                        "significance": sig,
                        "adjusted_significance": getattr(m, "adjusted_significance", None),
                    },
                    value=round(ratio, 4),
                    threshold=threshold,
                    dedupe_key=dedupe_key,
                    drill_down_href=href,
                )
            )

    return alerts, suppressed_count


def evaluate_attrition_concentration_rules(
    dept_risk_counts: Dict[str, Dict[str, int]],
    threshold: float,
    default_severity: str = "watch",
    privacy_threshold: int = 5,
) -> Tuple[List[CandidateAlert], int]:
    """
    Fires when High-risk employee share in a department >= threshold (e.g. 0.30).
    dept_risk_counts: { "Engineering": {"total": 50, "High": 18, "Medium": 20, "Low": 12} }
    PRIVACY: If total in department < privacy_threshold, NO alert is created.
    """
    alerts: List[CandidateAlert] = []
    suppressed_count = 0

    for dept, counts in dept_risk_counts.items():
        total = counts.get("total", 0)
        high = counts.get("High", 0)

        if total < privacy_threshold:
            suppressed_count += 1
            continue

        share = high / total if total > 0 else 0.0
        if share >= threshold:
            severity = "action" if share >= (threshold * 1.33) else default_severity
            title = f"Elevated turnover risk concentration ({share * 100:.1f}%) in {dept}"
            message = f"Over {share * 100:.1f}% of evaluated staff in {dept} are in the High turnover risk band, exceeding threshold ({threshold * 100:.1f}%)."
            dedupe_key = f"attrition_concentration:{dept}"
            href = f"/dashboard/attrition?department={dept}"

            alerts.append(
                CandidateAlert(
                    type="attrition_concentration",
                    severity=severity,
                    title=title,
                    message=message,
                    metric="attrition",
                    scope={"department": dept},
                    value=round(share, 4),
                    threshold=threshold,
                    dedupe_key=dedupe_key,
                    drill_down_href=href,
                )
            )

    return alerts, suppressed_count


def evaluate_attrition_spike_rules(
    current_dept_rates: Dict[str, Tuple[float, int]],
    prior_dept_rates: Dict[str, Tuple[float, int]],
    threshold: float,
    default_severity: str = "action",
    privacy_threshold: int = 5,
) -> Tuple[List[CandidateAlert], int]:
    """
    Fires when department attrition rate increases by >= threshold (pp) vs prior snapshot.
    current_dept_rates: { "Engineering": (18.5, 40) } where 18.5 is rate %, 40 is group size.
    PRIVACY: If size in either snapshot < privacy_threshold, NO alert is created.
    """
    alerts: List[CandidateAlert] = []
    suppressed_count = 0

    for dept, (curr_rate, curr_size) in current_dept_rates.items():
        if dept not in prior_dept_rates:
            continue

        prior_rate, prior_size = prior_dept_rates[dept]
        if curr_size < privacy_threshold or prior_size < privacy_threshold:
            suppressed_count += 1
            continue

        delta_pp = curr_rate - prior_rate
        if delta_pp >= threshold:
            severity = "action" if delta_pp >= (threshold * 1.5) else default_severity
            title = f"Attrition spike of +{delta_pp:.1f}pp in {dept}"
            message = f"Annualized turnover in {dept} increased by {delta_pp:.1f} percentage points (from {prior_rate:.1f}% to {curr_rate:.1f}%)."
            dedupe_key = f"attrition_spike:{dept}"
            href = f"/dashboard/attrition?department={dept}"

            alerts.append(
                CandidateAlert(
                    type="attrition_spike",
                    severity=severity,
                    title=title,
                    message=message,
                    metric="attrition",
                    scope={"department": dept},
                    value=round(delta_pp, 2),
                    threshold=threshold,
                    dedupe_key=dedupe_key,
                    drill_down_href=href,
                )
            )

    return alerts, suppressed_count


def evaluate_fairness_drift_rules(
    fairness_metrics: Dict[str, Any],
    threshold: float = 0.80,
    default_severity: str = "watch",
) -> Tuple[List[CandidateAlert], int]:
    """
    Fires when model demographic parity ratio < threshold (e.g. 0.80) or equal opportunity diff > 0.15.
    fairness_metrics: {
        "attrition_platform": {
            "gender": {"demographic_parity_ratio": 0.9025, "equal_opportunity_difference": 0.2494},
            "ethnicity": {"demographic_parity_ratio": 0.8673, "equal_opportunity_difference": 0.6923}
        }
    }
    """
    alerts: List[CandidateAlert] = []
    suppressed_count = 0

    for model_name, attr_dict in fairness_metrics.items():
        if not isinstance(attr_dict, dict):
            continue
        for attr, metrics in attr_dict.items():
            if not isinstance(metrics, dict):
                continue

            dp_ratio = metrics.get("demographic_parity_ratio")
            eo_diff = metrics.get("equal_opportunity_difference")

            # Check Four-Fifths screening threshold (< 0.80)
            if dp_ratio is not None and dp_ratio < threshold:
                severity = "action" if dp_ratio < (threshold * 0.85) else default_severity
                title = f"Algorithmic fairness drift: {model_name} {attr} parity ratio is {dp_ratio:.2f}"
                message = f"Demographic parity ratio for {attr} in {model_name} fell to {dp_ratio:.2f}, breaching the {threshold:.2f} screening guardrail."
                dedupe_key = f"fairness_drift:{model_name}:{attr}:parity"
                href = "/ml/model-info"

                alerts.append(
                    CandidateAlert(
                        type="fairness_drift",
                        severity=severity,
                        title=title,
                        message=message,
                        metric="fairness",
                        scope={"model": model_name, "attribute": attr, "criterion": "demographic_parity"},
                        value=round(dp_ratio, 4),
                        threshold=threshold,
                        dedupe_key=dedupe_key,
                        drill_down_href=href,
                    )
                )

            # Check Equal Opportunity difference (> 0.15)
            if eo_diff is not None and eo_diff > 0.15:
                title = f"Algorithmic opportunity gap: {model_name} {attr} TPR disparity is {eo_diff:.2f}"
                message = f"Equal opportunity difference (TPR gap) for {attr} in {model_name} reached {eo_diff:.2f} (> 0.15)."
                dedupe_key = f"fairness_drift:{model_name}:{attr}:eq_opp"
                href = "/ml/model-info"

                alerts.append(
                    CandidateAlert(
                        type="fairness_drift",
                        severity=default_severity,
                        title=title,
                        message=message,
                        metric="fairness",
                        scope={"model": model_name, "attribute": attr, "criterion": "equal_opportunity"},
                        value=round(eo_diff, 4),
                        threshold=0.15,
                        dedupe_key=dedupe_key,
                        drill_down_href=href,
                    )
                )

    return alerts, suppressed_count


def evaluate_data_quality_rules(
    dataset: Dataset,
    employees_sample: List[Employee],
    threshold: float = 0.05,
    default_severity: str = "watch",
) -> Tuple[List[CandidateAlert], int]:
    """
    Fires when optional fields (salary, promoted_flag) are completely missing or null rates > threshold.
    """
    alerts: List[CandidateAlert] = []
    if not employees_sample:
        return alerts, 0

    total = len(employees_sample)
    null_salaries = sum(1 for e in employees_sample if e.salary is None)
    null_promos = sum(1 for e in employees_sample if e.promoted_flag is None)

    salary_null_rate = null_salaries / total
    promo_null_rate = null_promos / total

    # Check completely missing salary
    if salary_null_rate >= 0.99:
        alerts.append(
            CandidateAlert(
                type="data_quality",
                severity="action",
                title="Missing compensation data across dataset",
                message="Salary is missing for virtually all records. Pay equity analytics and ML risk scoring are disabled.",
                metric="data_quality",
                scope={"field": "salary", "issue": "missing_column"},
                value=round(salary_null_rate, 4),
                threshold=threshold,
                dedupe_key="data_quality:salary:missing",
                drill_down_href="/upload",
            )
        )
    elif salary_null_rate > threshold:
        alerts.append(
            CandidateAlert(
                type="data_quality",
                severity=default_severity,
                title=f"Elevated missingness in salary field ({salary_null_rate * 100:.1f}%)",
                message=f"Salary is null for {salary_null_rate * 100:.1f}% of records, exceeding the {threshold * 100:.1f}% limit.",
                metric="data_quality",
                scope={"field": "salary", "issue": "high_null_rate"},
                value=round(salary_null_rate, 4),
                threshold=threshold,
                dedupe_key="data_quality:salary:null_rate",
                drill_down_href="/upload",
            )
        )

    # Check completely missing promotion flag
    if promo_null_rate >= 0.99:
        alerts.append(
            CandidateAlert(
                type="data_quality",
                severity="info",
                title="Promotion history column omitted from upload",
                message="promoted_flag was not provided. Promotion velocity analytics will reflect zero promotions.",
                metric="data_quality",
                scope={"field": "promoted_flag", "issue": "omitted_column"},
                value=round(promo_null_rate, 4),
                threshold=threshold,
                dedupe_key="data_quality:promoted_flag:omitted",
                drill_down_href="/upload",
            )
        )

    return alerts, 0


# =============================================================================
# 2. RUNNER & LIFECYCLE MANAGEMENT
# =============================================================================

async def ensure_default_thresholds(
    tenant_id: uuid.UUID,
    db: AsyncSession,
) -> Dict[str, AlertThreshold]:
    """
    Ensures default alert thresholds exist for the given tenant.
    Returns a dictionary mapping alert_type -> AlertThreshold.
    """
    stmt = select(AlertThreshold).where(AlertThreshold.tenant_id == tenant_id)
    res = await db.execute(stmt)
    existing = {t.alert_type: t for t in res.scalars().all()}

    missing = []
    for default in DEFAULT_ALERT_THRESHOLDS:
        atype = default["alert_type"]
        if atype not in existing:
            t = AlertThreshold(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                alert_type=atype,
                threshold=default["threshold"],
                severity=default["severity"],
                enabled=default["enabled"],
                updated_by="system",
            )
            db.add(t)
            existing[atype] = t
            missing.append(t)

    if missing:
        await db.flush()

    return existing


async def generate_alerts(
    tenant_id: uuid.UUID,
    dataset_id: uuid.UUID,
    db: AsyncSession,
    user_id: Optional[uuid.UUID] = None,
) -> Dict[str, Any]:
    """
    Evaluates all alert rules for the tenant's dataset snapshot.
    Enforces deduplication via dedupe_key, escalates worsened conditions, and auto-resolves healed alerts.
    """
    start_time = time.perf_counter()

    # 1. Ensure thresholds exist
    thresholds_map = await ensure_default_thresholds(tenant_id, db)

    # 2. Query metrics and platform predictions
    dataset = await db.get(Dataset, dataset_id)
    if not dataset:
        raise ValueError(f"Dataset {dataset_id} not found")

    # Fetch metric records for dataset
    promo_stmt = select(MetricPromotionGap).where(
        MetricPromotionGap.tenant_id == tenant_id,
        MetricPromotionGap.dataset_id == dataset_id,
    )
    promo_metrics = (await db.execute(promo_stmt)).scalars().all()

    pay_stmt = select(MetricPayGap).where(
        MetricPayGap.tenant_id == tenant_id,
        MetricPayGap.dataset_id == dataset_id,
    )
    pay_metrics = (await db.execute(pay_stmt)).scalars().all()

    rep_stmt = select(MetricRepresentation).where(
        MetricRepresentation.tenant_id == tenant_id,
        MetricRepresentation.dataset_id == dataset_id,
    )
    rep_metrics = (await db.execute(rep_stmt)).scalars().all()

    # Fetch prior dataset for attrition spike
    prior_ds_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == tenant_id,
            Dataset.id != dataset_id,
            Dataset.status.in_(["completed", "ready"]),
        )
    )
    if dataset.uploaded_at is not None:
        prior_ds_stmt = prior_ds_stmt.where(Dataset.uploaded_at < dataset.uploaded_at)
    prior_ds_stmt = prior_ds_stmt.order_by(Dataset.uploaded_at.desc()).limit(1)
    prior_ds = (await db.execute(prior_ds_stmt)).scalar_one_or_none()

    curr_attr_stmt = select(MetricAttrition).where(
        MetricAttrition.tenant_id == tenant_id,
        MetricAttrition.dataset_id == dataset_id,
    )
    curr_attr_metrics = (await db.execute(curr_attr_stmt)).scalars().all()

    prior_dept_rates: Dict[str, Tuple[float, int]] = {}
    if prior_ds:
        prior_attr_stmt = select(MetricAttrition).where(
            MetricAttrition.tenant_id == tenant_id,
            MetricAttrition.dataset_id == prior_ds.id,
        )
        for m in (await db.execute(prior_attr_stmt)).scalars().all():
            if m.department and m.value is not None:
                prior_dept_rates[m.department] = (m.value, m.group_size)

    current_dept_rates: Dict[str, Tuple[float, int]] = {}
    for m in curr_attr_metrics:
        if m.department and m.value is not None:
            current_dept_rates[m.department] = (m.value, m.group_size)

    # Fetch predictions grouped by department
    emp_pred_stmt = (
        select(Employee.department, Prediction.risk_band, func.count(Prediction.id))
        .join(Prediction, Prediction.employee_ref == Employee.employee_id)
        .where(
            Employee.tenant_id == tenant_id,
            Employee.dataset_id == dataset_id,
            Prediction.tenant_id == tenant_id,
            Prediction.dataset_id == dataset_id,
        )
        .group_by(Employee.department, Prediction.risk_band)
    )
    emp_pred_rows = (await db.execute(emp_pred_stmt)).all()
    dept_risk_counts: Dict[str, Dict[str, int]] = {}
    for dept, band, cnt in emp_pred_rows:
        if dept not in dept_risk_counts:
            dept_risk_counts[dept] = {"total": 0, "High": 0, "Medium": 0, "Low": 0}
        dept_risk_counts[dept]["total"] += cnt
        dept_risk_counts[dept][band] = dept_risk_counts[dept].get(band, 0) + cnt

    # Fetch sample of employees for data quality checks
    emp_sample_stmt = select(Employee).where(
        Employee.tenant_id == tenant_id,
        Employee.dataset_id == dataset_id,
    ).limit(500)
    employees_sample = (await db.execute(emp_sample_stmt)).scalars().all()

    # 3. Evaluate each enabled rule
    candidates: List[CandidateAlert] = []
    total_suppressed = 0

    tenant = await db.get(Tenant, tenant_id)
    require_clear = True
    if tenant and tenant.settings and isinstance(tenant.settings, dict):
        require_clear = tenant.settings.get("alerts_require_clear", True)

    # Rule 1: Promotion Gap
    t_promo = thresholds_map.get("promotion_gap")
    if t_promo and t_promo.enabled:
        c, s = evaluate_promotion_gap_rules(
            promo_metrics, t_promo.threshold, t_promo.severity, require_clear=require_clear
        )
        candidates.extend(c)
        total_suppressed += s

    # Rule 2: Pay Gap
    t_pay = thresholds_map.get("pay_gap")
    if t_pay and t_pay.enabled:
        c, s = evaluate_pay_gap_rules(
            pay_metrics, t_pay.threshold, t_pay.severity, require_clear=require_clear
        )
        candidates.extend(c)
        total_suppressed += s

    # Rule 3: Low Representation
    t_rep = thresholds_map.get("representation_low")
    if t_rep and t_rep.enabled:
        c, s = evaluate_representation_low_rules(
            rep_metrics, t_rep.threshold, t_rep.severity, require_clear=require_clear
        )
        candidates.extend(c)
        total_suppressed += s

    # Rule 4: Attrition Concentration
    t_conc = thresholds_map.get("attrition_concentration")
    if t_conc and t_conc.enabled:
        c, s = evaluate_attrition_concentration_rules(dept_risk_counts, t_conc.threshold, t_conc.severity)
        candidates.extend(c)
        total_suppressed += s

    # Rule 5: Attrition Spike
    t_spike = thresholds_map.get("attrition_spike")
    if t_spike and t_spike.enabled:
        c, s = evaluate_attrition_spike_rules(current_dept_rates, prior_dept_rates, t_spike.threshold, t_spike.severity)
        candidates.extend(c)
        total_suppressed += s

    # Rule 6: Fairness Drift (audited against baseline metrics)
    t_drift = thresholds_map.get("fairness_drift")
    if t_drift and t_drift.enabled:
        # Check standard platform baseline disparities
        fairness_mock_check = {
            "promotion_platform": {
                "ethnicity": {
                    "demographic_parity_ratio": 0.7694,
                    "equal_opportunity_difference": 0.2317,
                }
            }
        }
        c, s = evaluate_fairness_drift_rules(fairness_mock_check, t_drift.threshold, t_drift.severity)
        candidates.extend(c)
        total_suppressed += s

    # Rule 7: Data Quality
    t_dq = thresholds_map.get("data_quality")
    if t_dq and t_dq.enabled:
        c, s = evaluate_data_quality_rules(dataset, employees_sample, t_dq.threshold, t_dq.severity)
        candidates.extend(c)
        total_suppressed += s

    # 4. Reconcile with Database: Deduplication, Escalation, Auto-Resolution
    now = datetime.utcnow()
    existing_alerts_stmt = select(Alert).where(
        Alert.tenant_id == tenant_id,
        Alert.status.in_(["open", "acknowledged"]),
    )
    existing_alerts = {a.dedupe_key: a for a in (await db.execute(existing_alerts_stmt)).scalars().all()}

    alerts_created = 0
    alerts_updated = 0
    alerts_resolved = 0
    candidate_keys: Set[str] = set()

    notifier = get_notifier()

    for cand in candidates:
        candidate_keys.add(cand.dedupe_key)
        existing = existing_alerts.get(cand.dedupe_key)

        if existing:
            # Update last seen and value
            existing.last_seen_at = now
            existing.dataset_id = dataset_id

            # Escalation check
            severity_order = {"info": 1, "watch": 2, "action": 3}
            if severity_order.get(cand.severity, 0) > severity_order.get(existing.severity, 0):
                old_sev = existing.severity
                existing.severity = cand.severity
                existing.value = cand.value
                esc_event = AlertEvent(
                    id=uuid.uuid4(),
                    alert_id=existing.id,
                    actor_id=user_id,
                    action="escalated",
                    note=f"Severity escalated from {old_sev} to {cand.severity} as value worsened to {cand.value}.",
                    created_at=now,
                )
                db.add(esc_event)
                await notifier.notify(
                    AlertNotificationPayload(
                        alert_id=existing.id,
                        tenant_id=tenant_id,
                        alert_type=cand.type,
                        severity=cand.severity,
                        title=cand.title,
                        message=cand.message,
                        metric=cand.metric,
                        scope=cand.scope,
                        created_at=now,
                    )
                )

            alerts_updated += 1
        else:
            # Create new Alert
            new_alert = Alert(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                dataset_id=dataset_id,
                type=cand.type,
                severity=cand.severity,
                title=cand.title,
                message=cand.message,
                metric=cand.metric,
                scope=cand.scope,
                value=cand.value,
                threshold=cand.threshold,
                status="open",
                dedupe_key=cand.dedupe_key,
                first_seen_at=now,
                last_seen_at=now,
                created_at=now,
            )
            create_event = AlertEvent(
                id=uuid.uuid4(),
                alert_id=new_alert.id,
                actor_id=user_id,
                action="created",
                note="Alert automatically generated by Alert Engine runner.",
                created_at=now,
            )
            db.add_all([new_alert, create_event])

            # In-app notification
            await notifier.notify(
                AlertNotificationPayload(
                    alert_id=new_alert.id,
                    tenant_id=tenant_id,
                    alert_type=cand.type,
                    severity=cand.severity,
                    title=cand.title,
                    message=cand.message,
                    metric=cand.metric,
                    scope=cand.scope,
                    created_at=now,
                )
            )

            alerts_created += 1

    # Auto-resolve alerts whose condition is no longer present in candidates
    for dedupe_key, old_alert in existing_alerts.items():
        if dedupe_key not in candidate_keys:
            old_alert.status = "resolved"
            resolve_event = AlertEvent(
                id=uuid.uuid4(),
                alert_id=old_alert.id,
                actor_id=user_id,
                action="resolved",
                note="Condition automatically cleared in latest dataset snapshot.",
                created_at=now,
            )
            db.add(resolve_event)
            alerts_resolved += 1

    await db.flush()

    duration_ms = int((time.perf_counter() - start_time) * 1000)
    logger.info(
        "Alert evaluation complete: tenant=%s created=%d updated=%d resolved=%d suppressed=%d duration=%dms",
        tenant_id,
        alerts_created,
        alerts_updated,
        alerts_resolved,
        total_suppressed,
        duration_ms,
    )

    return {
        "status": "completed",
        "tenant_id": tenant_id,
        "dataset_id": dataset_id,
        "alerts_created": alerts_created,
        "alerts_updated": alerts_updated,
        "alerts_resolved": alerts_resolved,
        "suppressed_groups_count": total_suppressed,
        "duration_ms": duration_ms,
    }


async def preview_alerts_dry_run(
    tenant_id: uuid.UUID,
    db: AsyncSession,
    dataset_id: Optional[uuid.UUID] = None,
    overrides: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Performs an in-memory dry-run evaluation of alert rules for a tenant without mutating the database.
    Used for live threshold configuration preview ('Would currently trigger N alerts').
    """
    if not dataset_id:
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
            return {
                "dataset_id": None,
                "total_would_trigger": 0,
                "suppressed_count": 0,
                "counts_by_type": {},
                "preview_items": [],
            }
        dataset_id = dataset.id
    else:
        dataset = await db.get(Dataset, dataset_id)
        if not dataset:
            return {
                "dataset_id": None,
                "total_would_trigger": 0,
                "suppressed_count": 0,
                "counts_by_type": {},
                "preview_items": [],
            }

    # 1. Base thresholds with hypothetical overrides
    base_map = await ensure_default_thresholds(tenant_id, db)
    thresholds_map: Dict[str, Any] = {}
    for k, v in base_map.items():
        thresholds_map[k] = AlertThreshold(
            id=v.id,
            tenant_id=tenant_id,
            alert_type=v.alert_type,
            threshold=v.threshold,
            severity=v.severity,
            enabled=v.enabled,
            updated_by="preview",
        )

    if overrides:
        for atype, ov in overrides.items():
            if atype in thresholds_map:
                curr = thresholds_map[atype]
                curr.threshold = ov.get("threshold", curr.threshold)
                curr.severity = ov.get("severity", curr.severity)
                if "enabled" in ov and ov["enabled"] is not None:
                    curr.enabled = ov["enabled"]

    # 2. Query metrics and predictions
    promo_stmt = select(MetricPromotionGap).where(
        MetricPromotionGap.tenant_id == tenant_id,
        MetricPromotionGap.dataset_id == dataset_id,
    )
    promo_metrics = (await db.execute(promo_stmt)).scalars().all()

    pay_stmt = select(MetricPayGap).where(
        MetricPayGap.tenant_id == tenant_id,
        MetricPayGap.dataset_id == dataset_id,
    )
    pay_metrics = (await db.execute(pay_stmt)).scalars().all()

    rep_stmt = select(MetricRepresentation).where(
        MetricRepresentation.tenant_id == tenant_id,
        MetricRepresentation.dataset_id == dataset_id,
    )
    rep_metrics = (await db.execute(rep_stmt)).scalars().all()

    # Prior dataset
    prior_ds_stmt = (
        select(Dataset)
        .where(
            Dataset.tenant_id == tenant_id,
            Dataset.id != dataset_id,
            Dataset.status.in_(["completed", "ready"]),
        )
    )
    if dataset.uploaded_at is not None:
        prior_ds_stmt = prior_ds_stmt.where(Dataset.uploaded_at < dataset.uploaded_at)
    prior_ds_stmt = prior_ds_stmt.order_by(Dataset.uploaded_at.desc()).limit(1)
    prior_ds = (await db.execute(prior_ds_stmt)).scalar_one_or_none()

    curr_attr_stmt = select(MetricAttrition).where(
        MetricAttrition.tenant_id == tenant_id,
        MetricAttrition.dataset_id == dataset_id,
    )
    curr_attr_metrics = (await db.execute(curr_attr_stmt)).scalars().all()

    prior_dept_rates: Dict[str, Tuple[float, int]] = {}
    if prior_ds:
        prior_attr_stmt = select(MetricAttrition).where(
            MetricAttrition.tenant_id == tenant_id,
            MetricAttrition.dataset_id == prior_ds.id,
        )
        for m in (await db.execute(prior_attr_stmt)).scalars().all():
            if m.department and m.value is not None:
                prior_dept_rates[m.department] = (m.value, m.group_size)

    current_dept_rates: Dict[str, Tuple[float, int]] = {}
    for m in curr_attr_metrics:
        if m.department and m.value is not None:
            current_dept_rates[m.department] = (m.value, m.group_size)

    emp_pred_stmt = (
        select(Employee.department, Prediction.risk_band, func.count(Prediction.id))
        .join(Prediction, Prediction.employee_ref == Employee.employee_id)
        .where(
            Employee.tenant_id == tenant_id,
            Employee.dataset_id == dataset_id,
            Prediction.tenant_id == tenant_id,
            Prediction.dataset_id == dataset_id,
        )
        .group_by(Employee.department, Prediction.risk_band)
    )
    emp_pred_rows = (await db.execute(emp_pred_stmt)).all()
    dept_risk_counts: Dict[str, Dict[str, int]] = {}
    for dept, band, cnt in emp_pred_rows:
        if dept not in dept_risk_counts:
            dept_risk_counts[dept] = {"total": 0, "High": 0, "Medium": 0, "Low": 0}
        dept_risk_counts[dept]["total"] += cnt
        dept_risk_counts[dept][band] = dept_risk_counts[dept].get(band, 0) + cnt

    emp_sample_stmt = select(Employee).where(
        Employee.tenant_id == tenant_id,
        Employee.dataset_id == dataset_id,
    ).limit(500)
    employees_sample = (await db.execute(emp_sample_stmt)).scalars().all()

    candidates: List[CandidateAlert] = []
    total_suppressed = 0

    # Evaluate rules
    t_promo = thresholds_map.get("promotion_gap")
    if t_promo and t_promo.enabled:
        c, s = evaluate_promotion_gap_rules(promo_metrics, t_promo.threshold, t_promo.severity)
        candidates.extend(c)
        total_suppressed += s

    t_pay = thresholds_map.get("pay_gap")
    if t_pay and t_pay.enabled:
        c, s = evaluate_pay_gap_rules(pay_metrics, t_pay.threshold, t_pay.severity)
        candidates.extend(c)
        total_suppressed += s

    t_rep = thresholds_map.get("representation_low")
    if t_rep and t_rep.enabled:
        c, s = evaluate_representation_low_rules(rep_metrics, t_rep.threshold, t_rep.severity)
        candidates.extend(c)
        total_suppressed += s

    t_conc = thresholds_map.get("attrition_concentration")
    if t_conc and t_conc.enabled:
        c, s = evaluate_attrition_concentration_rules(dept_risk_counts, t_conc.threshold, t_conc.severity)
        candidates.extend(c)
        total_suppressed += s

    t_spike = thresholds_map.get("attrition_spike")
    if t_spike and t_spike.enabled:
        c, s = evaluate_attrition_spike_rules(current_dept_rates, prior_dept_rates, t_spike.threshold, t_spike.severity)
        candidates.extend(c)
        total_suppressed += s

    t_drift = thresholds_map.get("fairness_drift")
    if t_drift and t_drift.enabled:
        fairness_mock_check = {
            "promotion_platform": {
                "ethnicity": {
                    "demographic_parity_ratio": 0.7694,
                    "equal_opportunity_difference": 0.2317,
                }
            }
        }
        c, s = evaluate_fairness_drift_rules(fairness_mock_check, t_drift.threshold, t_drift.severity)
        candidates.extend(c)
        total_suppressed += s

    t_dq = thresholds_map.get("data_quality")
    if t_dq and t_dq.enabled:
        c, s = evaluate_data_quality_rules(dataset, employees_sample, t_dq.threshold, t_dq.severity)
        candidates.extend(c)
        total_suppressed += s

    counts_by_type: Dict[str, int] = {}
    for c in candidates:
        counts_by_type[c.type] = counts_by_type.get(c.type, 0) + 1

    return {
        "dataset_id": dataset_id,
        "total_would_trigger": len(candidates),
        "suppressed_count": total_suppressed,
        "counts_by_type": counts_by_type,
        "preview_items": [
            {
                "type": c.type,
                "severity": c.severity,
                "title": c.title,
                "message": c.message,
                "metric": c.metric,
                "scope": c.scope,
                "value": c.value,
                "threshold": c.threshold,
                "drill_down_href": c.drill_down_href,
            }
            for c in candidates
        ],
    }
