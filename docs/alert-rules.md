# Inclusion Analytics — Alert Engine Rules & Privacy Protocol

The **Alert Engine** evaluates organizational health, compensation equity, retention vulnerability, algorithmic fairness, and data integrity across dataset snapshots.
It runs automatically after dataset ingestion, metric computation, and model rescoring, or on-demand via `POST /alerts/run`.

---

## 1. Privacy & Suppression Protocol

> [!IMPORTANT] Core Privacy Rule
> Under institutional privacy and statistical disclosure control standards, **no alert may ever be triggered for or reference a cohort containing fewer than 5 individuals** (the configurable `privacy_suppression_threshold`, default = 5).
> 
> Furthermore:
> 1. **Zero Cohort Size Exposure**: The number of individuals in a suppressed cohort must **never** appear in the alert title, message, scope payload, metadata, or system logs.
> 2. **Zero Suppression Rate Exposure**: Rates or percentages for suppressed cohorts must never be displayed or stored.
> 3. **Non-Leakage Aggregate Notice**: When one or more cohorts trigger an alert condition but are suppressed for privacy, the engine omits those cohorts and appends an aggregate institutional notice:
>    *"Some groups hidden to protect individual privacy (< 5 people)."*

---

## 2. Rule Specifications & Examples

### Rule 1: `promotion_gap`
- **Rule Purpose**: Detects departments or demographic segments where promotional velocity lags significantly behind the organizational baseline.
- **Metric Source**: `MetricPromotionGap` records.
- **Evaluation Logic**:
  $$\text{Gap} = |\text{Focal Promotion Rate} - \text{Reference Promotion Rate}|$$
  An alert triggers if $\text{Gap} \ge \text{threshold}$ (measured in percentage points).
- **Default Threshold**: $10.0\text{ pp}$ (Severity: `action` if $\ge 15.0\text{ pp}$, `watch` if $10.0\text{ pp} - 15.0\text{ pp}$).
- **Privacy Check**: `group_size >= 5` and `reference_size >= 5`.
- **Worked Example**:
  - Department: Engineering
  - Female Promotion Rate: $16.7\%$ ($N = 6$)
  - Non-Female Promotion Rate: $35.7\%$ ($N = 14$)
  - $\text{Gap} = 19.0\text{ pp} \ge 15.0\text{ pp}$ threshold.
  - **Output**: Severity `action`. Title: *"Promotion velocity gap exceeds 15.0pp in Engineering"*. Message: *"Disparity of 19.0 percentage points detected for Female staff compared to reference group in Engineering."*

---

### Rule 2: `pay_gap`
- **Rule Purpose**: Flags unadjusted or within-job-level median compensation disparities between demographic groups.
- **Access Control**: **Admin-Only Visibility**. Viewers cannot view pay gap alerts without explicit salary access permissions.
- **Metric Source**: `MetricPayGap` records.
- **Evaluation Logic**:
  $$\text{Disparity \%} = \frac{\text{Reference Median Salary} - \text{Focal Median Salary}}{\text{Reference Median Salary}} \times 100\%$$
  An alert triggers if $\text{Disparity \%} \ge \text{threshold}$.
- **Default Threshold**: $5.0\%$ (Severity: `action` if $\ge 10.0\%$, `watch` if $5.0\% - 10.0\%$).
- **Privacy Check**: `group_size >= 5` and `reference_size >= 5`.
- **Worked Example**:
  - Department: Natural Sciences (Job Level: Senior)
  - Female Median Salary: \$105,000 ($N = 8$)
  - Reference Median Salary: \$120,000 ($N = 12$)
  - $\text{Disparity \%} = \frac{120,000 - 105,000}{120,000} = 12.5\% \ge 10.0\%$.
  - **Output**: Severity `action`. Title: *"Pay disparity exceeds 10.0% in Natural Sciences (Senior)"*.

---

### Rule 3: `representation_low`
- **Rule Purpose**: Identifies departments or divisions where the proportion of under-represented staff falls below the institutional diversity benchmark.
- **Metric Source**: `MetricRepresentation` records.
- **Evaluation Logic**:
  $$\text{Representation Ratio} = \frac{\text{Focal Group Count}}{\text{Total Department Headcount}}$$
  An alert triggers if $\text{Representation Ratio} \le \text{threshold}$.
- **Default Threshold**: $0.20$ ($20.0\%$).
- **Default Severity**: `watch` (escalates to `action` if $\le 0.10$).
- **Privacy Check**: Total department headcount $\ge 10$, focal group $\ge 5$.
- **Worked Example**:
  - Department: Computer Science
  - Headcount: $50$
  - Under-represented Faculty: $6$ ($12.0\%$).
  - Ratio: $0.12 \le 0.20$ threshold.
  - **Output**: Severity `watch`. Title: *"Under-represented staff share is 12.0% in Computer Science"*.

---

### Rule 4: `attrition_concentration`
- **Rule Purpose**: Identifies departments with a disproportionate density of employees flagged as **High turnover risk** by the Platform ML model.
- **Metric Source**: `Prediction` records joined with employee departments.
- **Evaluation Logic**:
  $$\text{High Risk Share} = \frac{\text{Count of Employees with Risk Band 'High' in Dept}}{\text{Total Scored Employees in Dept}}$$
  An alert triggers if $\text{High Risk Share} \ge \text{threshold}$.
- **Default Threshold**: $0.30$ ($30.0\%$).
- **Default Severity**: `action` if $\ge 0.40$, `watch` if $0.30 - 0.40$.
- **Privacy Check**: Department scored count $\ge 5$.
- **Worked Example**:
  - Department: Business School
  - Scored Employees: $40$
  - Employees in "High" Risk Band: $14$ ($35.0\%$).
  - $0.35 \ge 0.30$ threshold.
  - **Output**: Severity `watch`. Title: *"Elevated turnover risk concentration (35.0%) in Business School"*.

---

### Rule 5: `attrition_spike`
- **Rule Purpose**: Flags departments experiencing a sharp increase in annualized turnover rate compared to the previous historical dataset snapshot.
- **Metric Source**: `MetricAttrition` across consecutive snapshot dates.
- **Evaluation Logic**:
  $$\Delta \text{Attrition} = \text{Current Dept Attrition Rate} - \text{Prior Dept Attrition Rate}$$
  An alert triggers if $\Delta \text{Attrition} \ge \text{threshold}$ (measured in percentage points).
- **Default Threshold**: $5.0\text{ pp}$.
- **Default Severity**: `action` if $\ge 8.0\text{ pp}$, `watch` if $5.0\text{ pp} - 8.0\text{ pp}$.
- **Privacy Check**: Department size in both snapshots $\ge 5$.
- **Worked Example**:
  - Department: Student Affairs
  - Prior Snapshot Attrition: $8.5\%$
  - Current Snapshot Attrition: $14.2\%$
  - $\Delta = 5.7\text{ pp} \ge 5.0\text{ pp}$ threshold.
  - **Output**: Severity `watch`. Title: *"Attrition rate increased by 5.7pp in Student Affairs"*.

---

### Rule 6: `fairness_drift`
- **Rule Purpose**: Detects when algorithmic demographic parity or equal opportunity metrics drop below acceptable equity screening thresholds.
- **Metric Source**: `fairness_snapshot` results or model metadata audit reports.
- **Evaluation Logic**:
  An alert triggers if $\text{Demographic Parity Ratio} < \text{threshold}$ (Four-Fifths Rule screening heuristic) OR $\text{Equal Opportunity Difference} > 0.15$.
- **Default Threshold**: Parity Ratio $< 0.80$, Equal Opportunity Difference $> 0.15$.
- **Default Severity**: `watch` (escalates to `action` if Parity Ratio $< 0.70$).
- **Privacy Check**: Intersectional and protected group cells must contain $\ge 30$ individuals in the fairness audit frame; smaller cells are marked `insufficient_data` and do not generate drift alerts.
- **Worked Example**:
  - Promotion Model: Ethnicity Parity Ratio on live dataset evaluates to $0.74 < 0.80$.
  - **Output**: Severity `watch`. Title: *"Algorithmic fairness drift: Promotion parity ratio fell to 0.74"*.

---

### Rule 7: `data_quality`
- **Rule Purpose**: Protects downstream analytics from distorted conclusions caused by missing essential columns or excessive null rates.
- **Metric Source**: Dataset ingestion schema validation and column profile.
- **Evaluation Logic**:
  Triggers if:
  1. Key optional columns (`salary`, `promoted_flag`) are entirely absent from the upload; or
  2. Any core column exceeds the maximum allowed null rate (default: $5.0\%$).
- **Default Threshold**: Null rate $> 0.05$ ($5.0\%$).
- **Default Severity**: `info` if optional column omitted, `watch` if null rate between $5\% - 15\%$, `action` if $> 15\%$.
- **Worked Example**:
  - Dataset Upload: `salary` missing for $18.2\%$ of records.
  - **Output**: Severity `action`. Title: *"Data quality warning: High missingness in salary field (18.2%)"*.

---

## 3. Lifecycle & Escalation

### 3.1 Deduplication Key
Alerts are uniquely identified by a deterministic `dedupe_key`:
$$\text{dedupe\_key} = \text{f"}\{\text{type}\}:\{\text{department}\}:\{\text{dimension}\}:\{\text{group\_key}\}\text{"}$$
- If an alert with the same `dedupe_key` is already `open` or `acknowledged`, the runner updates `last_seen_at` without duplicating the entry.
- **Escalation**: If the underlying disparity value has worsened (e.g., gap widened from $11\text{pp}$ to $17\text{pp}$), the severity is automatically escalated (e.g. from `watch` to `action`), and an escalation event is logged in `alert_events`.

### 3.2 Auto-Resolution
- When a subsequent dataset snapshot demonstrates that the condition has resolved (e.g., promotion gap narrowed to $4\text{pp} < 10\text{pp}$), the alert status transitions to `resolved`.
- A system event is appended to `alert_events`: `action="resolved"`, `note="Condition automatically cleared in latest dataset snapshot."`.

---

## 4. Default Tenant Thresholds Configuration

| Alert Type | Threshold | Severity | Enabled | Metric Units |
|---|---|---|---|---|
| `promotion_gap` | $10.0$ | `action` | `True` | Percentage points (pp) |
| `pay_gap` | $5.0$ | `action` | `True` | Percent disparity (%) |
| `representation_low` | $0.20$ | `watch` | `True` | Ratio (0.0 - 1.0) |
| `attrition_concentration` | $0.30$ | `watch` | `True` | Ratio (0.0 - 1.0) |
| `attrition_spike` | $5.0$ | `action` | `True` | Percentage points (pp) |
| `fairness_drift` | $0.80$ | `watch` | `True` | Parity ratio (< 0.80 flags) |
| `data_quality` | $0.05$ | `watch` | `True` | Null rate ratio (0.0 - 1.0) |

