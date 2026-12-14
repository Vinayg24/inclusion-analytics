# Inclusion Analytics — Statistical Insight Rules & Thresholds

This document defines the deterministic, transparent rules used by `GET /metrics/insights` to generate human-readable equity alerts and highlights for institutional administrators and HR leaders.

> **Zero LLM / Zero Black-Box Guarantee**: All insights are derived from auditable, deterministic statistical threshold rules. No non-deterministic generative models or external APIs are used.

---

## 1. Core Principles

1. **Strict Privacy Safeguard**: An insight must **NEVER** reference, evaluate, or disclose any demographic cohort smaller than the privacy threshold ($k < 5$). If a department or subgroup is suppressed, it is completely ineligible for inclusion in insights.
2. **Deterministic Ranking**: Potential insights are scored by absolute deviation from parity and severity (`action` > `watch` > `info`). The top 3–5 highest priority items are returned.
3. **Role-Based Filtering**: If the caller has the `viewer` role and `VIEWER_CAN_SEE_PAY_GAP` is `false`, pay disparity insights are filtered out before returning.

---

## 2. Statistical Rules & Alert Thresholds

### Rule 1: Widest Promotion Gap Disparity
- **Metric**: `promotion-gap` (percentage points difference between focus group and reference group).
- **Evaluation**: Scans unsuppressed groups within each department for the largest negative promotion disparity.
- **Thresholds**:
  - Disparity $\le -8.0$ percentage points $\to$ `severity: "action"`
  - $-8.0 < \text{Disparity} \le -4.0$ percentage points $\to$ `severity: "watch"`
  - $\text{Disparity} > -4.0$ percentage points $\to$ `severity: "info"`
- **Message Format**:
  `"Promotion gap is widest in {department} ({gap:+.1f} percentage points for {group})."`
- **Link**: `"/dashboard?tab=promotion_gap"`

---

### Rule 2: Widest Pay Disparity
- **Metric**: `pay-gap` (percentage median compensation deficit).
- **Evaluation**: Evaluates unadjusted and within-job-level median compensation gaps across unsuppressed departmental cohorts.
- **Thresholds**:
  - Deficit $\ge 10.0\%$ $\to$ `severity: "action"`
  - $5.0\% \le \text{Deficit} < 10.0\%$ $\to$ `severity: "watch"`
  - $\text{Deficit} < 5.0\%$ $\to$ `severity: "info"`
- **Message Format**:
  `"Median pay disparity stands at {gap:.1f}% in {department} for {group}."`
- **Link**: `"/dashboard?tab=pay_gap"`

---

### Rule 3: Turnover & Attrition Anomaly
- **Metric**: `attrition` (annualized departure rate).
- **Evaluation**: Compares a cohort's departure velocity against the institutional average turnover rate.
- **Thresholds**:
  - Excess above institutional baseline $\ge 5.0$ percentage points $\to$ `severity: "action"`
  - Excess between $2.5$ and $5.0$ percentage points $\to$ `severity: "watch"`
  - Cohort departure within $\pm 2.5$ points of benchmark $\to$ `severity: "info"`
- **Message Format**:
  `"Annual turnover rate in {department} is elevated by {diff:+.1f} percentage points above institutional average."`
- **Link**: `"/dashboard?tab=attrition"`

---

### Rule 4: Representation Parity Deficit
- **Metric**: `representation` (representation ratio: unit share / institution share).
- **Evaluation**: Scans departmental cohorts where representation of under-represented groups significantly lags institutional availability.
- **Thresholds**:
  - Ratio $< 0.70$ (over 30% under-represented) $\to$ `severity: "action"`
  - $0.70 \le \text{Ratio} < 0.85$ $\to$ `severity: "watch"`
  - $\text{Ratio} \ge 0.85$ $\to$ `severity: "info"`
- **Message Format**:
  `"Representation ratio for {group} in {department} is {ratio:.2f} (under-represented relative to institution benchmark)."`
- **Link**: `"/dashboard?tab=representation"`

---

### Rule 5: Balanced Parity Baseline
- **Condition**: Triggered when no metric triggers an `action` or `watch` threshold.
- **Severity**: `"info"`
- **Message**:
  `"All monitored demographic groups are within balanced baseline targets across academic and operational departments."`
- **Link**: `"/dashboard"`

