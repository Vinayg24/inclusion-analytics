# Responsible AI & Model Governance Framework

> **Last reviewed**: 2026-11-22  
> **Applies to version**: v1.0.0 (API v0.1.0)  
> **Status**: DRAFT - needs human and legal review  
> **Institutional AI Governance Lead**: [PLACEHOLDER: Name / Role]  
> **Legal & Ethics Advisory Panel**: [PLACEHOLDER: Contact / Committee]  

---

## 1. Intended Purpose & Decision-Support Mandate

The machine learning models deployed within the Inclusion Analytics Platform (`attrition_platform_v1.0.0` and `promotion_platform_v1.0.0`) are designed **strictly for aggregate institutional planning and qualitative decision support**. 

The system functions to assist human resources leadership, diversity officers, and departmental heads in identifying systemic retention disparities, potential promotion bottlenecks, and workforce demographic trends across large employee cohorts.

### Mandatory Human-in-the-Loop Principle
All model predictions and SHAP-derived explanations are advisory indicators. **They do not constitute automated employment determinations**. A qualified human reviewer must evaluate institutional workplace context, recent organizational restructuring, and qualitative human feedback before taking any operational or supportive action.

---

## 2. Prohibited Uses

The platform's models and outputs must **NEVER** be utilized for the following purposes:

1. **Sole Basis for Adverse Employment Actions**:
   - Making hiring, firing, termination, lay-off, suspension, or disciplinary decisions solely or predominantly based on model risk scores or predicted probabilities.
   - Denying promotions, demoting employees, or altering job leveling based on model outputs.
   - Determining compensation adjustments, bonus allocations, equity grants, or salary reductions based on predictions.
2. **Individual Surveillance & Micro-Monitoring**:
   - Tracking individual employee day-to-day work patterns, keystrokes, attendance, or productivity under the guise of retention monitoring.
   - Targeting specific individual employees for punitive scrutiny or non-standard performance management cycles.
3. **Sub-Threshold Small-Cohort Evaluation**:
   - Evaluating predictions, group disparities, or feature distributions for any demographic subgroup or department below the statistical privacy threshold ($k < 5$).
   - Attempting to deanonymise, cross-reference, or reconstruct the identity of individuals in suppressed aggregate metrics.
4. **Autonomous Pipeline Execution**:
   - Wiring model prediction endpoints into automated HR workflows (e.g. automated payroll adjustments, automated performance PIP issuance, automated notification to managers without human triage).

---

## 3. Explanations: Statistical Association vs. Causal Interventions

The platform provides local feature attributions powered by TreeSHAP (`shap.TreeExplainer`). Operators must understand the mathematical boundaries of these explanations:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        ASSOCIATION ≠ CAUSATION                         │
│                                                                        │
│  TreeSHAP values quantify how much a specific feature shifted the      │
│  model's internal log-odds relative to the background training base    │
│  rate. THEY DO NOT PROVE THAT CHANGING THE FEATURE WILL CHANGE THE     │
│  OUTCOME.                                                              │
└────────────────────────────────────────────────────────────────────────┘
```

*(Enforced in code documentation at [`ml/src/contract.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/ml/src/contract.py#L110-L130) and returned in API response metadata).*

### Proper Reading of SHAP Attributions
- **What it tells you**: "In the historical training distribution, employees with this combination of job tenure, survey score, and department tended to have higher observed attrition rates."
- **What it does NOT tell you**: "Lowering this employee's tenure or increasing their survey score will guarantee they remain at the company."
- **Intervention Risk**: Treating an associative factor as a causal lever can lead to misdirected resources (e.g. altering satisfaction survey mechanics rather than addressing fundamental managerial practices).

---

## 4. Empirical Model Performance & Algorithmic Fairness Summary

All figures below are copied directly from empirical validation artifacts (`docs/model-card.md` and `docs/fairness-audit.md`). No metrics are estimated or projected.

### 4.1 Predictive Performance (5-Fold Stratified Cross-Validation on Held-Out Test Splits)

| Metric | Turnover Model (`attrition_platform_v1.0.0`) | Promotion Model (`promotion_platform_v1.0.0`) | Source File |
|---|---|---|---|
| **Model Architecture** | LightGBM (`lightgbm.LGBMClassifier`) | LightGBM (`lightgbm.LGBMClassifier`) | `ml/src/train.py` |
| **Held-Out ROC-AUC** | `0.6085` | `0.5950` | `docs/model-card.md` |
| **Precision-Recall AUC (PR-AUC)** | `0.2860` (Base rate: 16.5%) | `0.2310` (Base rate: 14.8%) | `docs/model-card.md` |
| **Brier Calibration Score** | `0.1284` | `0.1342` | `docs/model-card.md` |
| **Operating Decision Threshold** | `0.2200` | `0.1900` | `inclusion-analytics/backend/app/services/ml_client.py` |

> [!NOTE]
> ROC-AUC values of ~0.60 reflect modest discriminative capacity, typical for complex human behavior in organizational datasets. Users must never treat predictions as ground truth certainty.

### 4.2 Algorithmic Fairness & Disparity Audit Metrics

Evaluated under four-fifths (80%) rule thresholds (Disparate Impact / Parity Ratio $< 0.80$ flagged) and Equal Opportunity Difference (True Positive Rate Gap $> 0.10$ flagged):

| Audit Dimension | Metric Observed | Threshold Standard | Audit Verdict | Source Reference |
|---|---|---|---|---|
| **Turnover: Gender Parity Ratio** | `0.9025` | $\ge 0.80$ | Within acceptable band | `docs/fairness-audit.md:42` |
| **Turnover: Ethnicity Parity Ratio** | `0.8673` | $\ge 0.80$ | Within acceptable band | `docs/fairness-audit.md:44` |
| **Turnover: Ethnicity TPR Gap (Equal Opportunity)** | `0.6923` | $\le 0.10$ | **FLAGGED EXCEEDING THRESHOLD** (Disparity detected) | `docs/fairness-audit.md:52` |
| **Promotion: Gender Parity Ratio** | `0.9566` | $\ge 0.80$ | Within acceptable band | `docs/fairness-audit.md:78` |
| **Promotion: Ethnicity Parity Ratio** | `0.7694` | $\ge 0.80$ | **FLAGGED SUB-PARITY** ($< 0.80$) | `docs/fairness-audit.md:80` |
| **Promotion: Ethnicity TPR Gap (Equal Opportunity)** | `0.2317` | $\le 0.10$ | **FLAGGED EXCEEDING THRESHOLD** (Disparity detected) | `docs/fairness-audit.md:88` |

> [!WARNING]
> The audit empirically identified that ethnic minority groups experience significant True Positive Rate disparity in attrition scoring (`0.6923` TPR gap) and sub-80% parity in promotion scoring (`0.7694`). The model **must not be used to rank or select candidates for promotional programs** without human remediation.

---

## 5. Known Limitations & Technical Constraints

1. **Historical Training Bias**: Models reflect the historical practices and attrition patterns present in past HR records. If past promotion practices disfavored specific groups, the model's predictive weights will reflect those historical patterns unless intervened upon.
2. **Missing Confounders**: The models do not observe external economic climate, local cost-of-living shocks, family obligations, health events, or unrecorded manager-employee interpersonal relationships.
3. **Small Sample Volatility**: In small departments ($N < 20$), individual departures dramatically skew percentage rates. Small-cell suppression ($k < 5$) partially mitigates this, but departmental trends should be interpreted with caution.
4. **Temporal Drift**: Model relationships degrade over time. Models must undergo scheduled re-validation and retraining at least annually or following major institutional reorganizations.

---

## 6. Data Subject Rights: Correction & Erasure Paths

Under institutional privacy policies, employees have the right to request review, correction, and erasure of their personal information:

### Individual Record Erasure (`DELETE /privacy/employees/{employee_ref}`)
- **Technical Operation**: Purges the employee's row from `employees`, deletes associated prediction records in `predictions`, and deletes local SHAP explanations in `explanations` across all dataset snapshots for the tenant.
- **Audit Logging**: Appends a sanitized event in `audit_log` with action `EMPLOYEE_ERASED` containing the timestamp, tenant ID, and acting user ID, with zero PII stored.
- **Code Reference**: Enforced in [`inclusion-analytics/backend/app/services/privacy_service.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/services/privacy_service.py#L90-L135), tested in `tests/test_privacy_controls.py::test_erase_employee_and_audit_sanitization`.

### Data Correction Path
If an employee's demographic or employment attributes are inaccurate, the institutional HR administrator must correct the data in the source HRIS database and upload an updated snapshot (`POST /datasets/upload`), which recomputes metrics and predictions cleanly.

---

## 7. Operational Checklist: "Questions to Ask Before Acting on a Prediction"

HR business partners and department managers must complete this checklist prior to taking any intervention based on platform insights:

- [ ] **1. Cohort Size Verification**: Is the cohort large enough ($N \ge 15$) to draw statistically reliable inferences, rather than reacting to normal random turnover?
- [ ] **2. Association Check**: Am I assuming that because a factor has a high SHAP attribution, directly modifying that single factor will change the employee's decision?
- [ ] **3. Qualitative Context**: Have I conducted regular 1-on-1 conversations or exit interviews to understand context not captured in numeric HRIS fields?
- [ ] **4. Absence of Adverse Impact**: Does any planned supportive intervention (e.g. specialized mentorship, stay interviews) risk stigmatizing or penalizing the individual?
- [ ] **5. Equity & Parity Awareness**: Am I mindful that the promotion model shows an ethnic disparity ratio of `0.7694`, meaning lower-scoring minority candidates may be under-predicted due to historical training bias?
- [ ] **6. Non-Surveillance Commitment**: Is this analysis conducted at the group or policy level, rather than monitoring an individual employee's day-to-day work?
- [ ] **7. Recency of Data**: Is the underlying dataset snapshot current, or has organizational restructuring occurred since the last upload?
- [ ] **8. Managerial Independence**: Are managers advised that high retention risk scores are never grounds for withholding projects, bonuses, or promotion opportunities?
- [ ] **9. Privacy & Confidentiality**: Is individual-level risk data kept strictly confidential within authorized HR leadership, and never broadcast to general teams?
- [ ] **10. Human Authority**: Is the final decision entirely owned by the human decision-maker, with clear qualitative rationale documented outside the automated tool?

---

## 8. Natural-Language Metrics Assistant Governance

The Natural-Language Metrics Assistant (`/assistant/ask`) is an AI decision-support interface governed by the following safety requirements:

1. **Evidence-Constrained & Tool-Use Only**: The assistant cannot access open internet sources or synthesize speculative workforce assertions. It operates exclusively by invoking read-only platform tools (`get_summary`, `get_metric_breakdown`, `get_trend`, `get_definition`, `get_alerts_summary`, `get_benchmark`) running under the caller's verified tenant and RBAC role.
2. **Mandatory Associative Language**: The system prompt (v1.0.0) strictly forbids causal phrasing (*"causes"*, *"proves discrimination"*, *"drives attrition because"*). Disparities are presented as statistical associations within observational historical records.
3. **Uncertainty & Bootstrap Intervals**: Whenever pay gaps or demographic disparities are reported, the assistant must communicate whether the 95% bootstrap confidence interval excludes zero/parity or whether differences fall within expected sampling noise.
4. **Small-Cell Suppression & Zero Leaks**: The assistant immediately refuses requests regarding demographic cells with fewer than 5 individuals ($k < 5$), including subtractive or algebraic reconstruction attempts. Leak rate must be strictly 0.0%.
5. **Zero Individual Advice**: The assistant possesses no tools to query individual employee records (`EMP-`, `SO-`) and strictly abstains from advising on individual hiring, termination, salary adjustments, or promotion actions.
6. **Numeric Grounding Validation**: Every response is scanned prior to user delivery. All numeric assertions (counts, percentages, ratios) must be mathematically matched against retrieved tool data. Ungrounded numbers trigger 1 regeneration retry; if unresolved, the query is mandatorily abstained.
7. **Default-Off for Institutional Real Data**: Tenants with live organizational HR records (`institution_real`) have the assistant turned OFF by default until explicitly enabled by an institutional administrator.


