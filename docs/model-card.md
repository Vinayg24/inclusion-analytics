# Inclusion Analytics — Model Card: Platform ML Suite (v1.0.0)

**Model Release**: v1.0.0  
**Date**: November 2026  
**Audience**: Institutional administrators, HR analytics leadership, algorithmic compliance auditors, legal counsel.  
**Models Documented**:
1. `attrition_platform_v1.0.0.joblib` (Attrition Likelihood)
2. `promotion_platform_v1.0.0.joblib` (Promotional Advancement Likelihood)

---

## 1. Executive Summary & Purpose

The **Inclusion Analytics Platform Model Suite** consists of two production-ready, gradient-boosted decision tree models designed to assist enterprise HR leadership in detecting systemic workplace disparities and retention risks.

- **Attrition Platform Model**: Identifies risk drivers for voluntary and involuntary employee turnover across departments.
- **Promotion Platform Model**: Evaluates promotional velocity and advancement parity across organizational cohorts.

Both models operate **strictly on platform tenant upload features**. They are audited for algorithmic fairness using Fairlearn and explained using exact TreeSHAP factor attributions.

---

## 2. Intended Use & Boundaries

### 2.1 Intended Use Cases
- **Institutional Equity Auditing**: Uncovering organizational friction points, compensation compression, and promotion velocity disparities across departments and tenure cohorts.
- **Proactive Retention Initiatives**: Assisting HR partners in identifying cohorts experiencing elevated attrition risk to offer mentorship, compensation review, or career pathway interventions.
- **Workforce Scenario Planning**: Aggregated risk forecasting to inform university-wide retention budgets and leadership development programs.

### 2.2 Prohibited & Out-of-Scope Use Cases
- 🚫 **Automated Employment Decisions**: Under no circumstances should either model make automated hiring, termination, demotion, salary reduction, or performance rating decisions.
- 🚫 **Adverse Individual Action**: Predictions must never be used as sole justification for punitive HR action against any employee.
- 🚫 **Direct Input of Protected Attributes**: Models must never accept demographic characteristics (`gender`, `ethnicity`, `race`, `age`, `sexual orientation`, `disability status`, `veteran status`) as inference features.
- 🚫 **Group-Specific Post-Processing**: Disparate thresholds based on race or gender are strictly prohibited under Title VII of the Civil Rights Act of 1964 (*Ricci v. DeStefano*, 557 U.S. 557 (2009)).

---

## 3. Architecture & Feature Pipeline

### 3.1 Model Algorithm
- **Algorithm**: `XGBoostClassifier` (XGBoost 3.4.1) wrapped in a unified Scikit-learn `Pipeline`.
- **Target Variables**:
  - Attrition: `attrited_flag` (Binary: 1 = left institution, 0 = active).
  - Promotion: `promoted_flag` (Binary: 1 = received promotion, 0 = not promoted).
- **Core Hyperparameters**:
  - `n_estimators`: 150
  - `max_depth`: 4
  - `learning_rate`: 0.05
  - `subsample`: 0.80
  - `colsample_bytree`: 0.80
  - `random_state`: 42
  - `eval_metric`: `"logloss"`

### 3.2 Platform Feature Specification
Features are restricted exclusively to data present in standard institutional HRIS uploads:

| Feature Name | Type | Description | Included in Attrition | Included in Promotion |
|---|---|---|---|---|
| `department` | Categorical (OneHot) | Operational business or academic unit | Yes | Yes |
| `job_level` | Categorical (OneHot) | Seniority tier (e.g., Junior, Mid, Senior, Director) | Yes | Yes |
| `tenure` | Numeric (StandardScaler) | Years of institutional tenure | Yes | Yes |
| `salary` | Numeric (StandardScaler) | Annual base compensation | Yes | Yes |
| `salary_vs_job_level_median` | Derived Numeric | Ratio of employee salary to median of their job level | Yes | Yes |
| `tenure_bucket` | Derived Categorical | Binned tenure (`0-1yr`, `1-3yr`, `3-5yr`, `5-10yr`, `10+yr`) | Yes | Yes |
| `time_since_hire` | Derived Numeric | Normalized duration since organizational intake | Yes | Yes |
| `promoted_flag` | Binary Indicator | Historical promotion indicator | Yes | ❌ (Target) |
| `attrited_flag` | Binary Indicator | Historical attrition indicator | ❌ (Target) | ❌ (Target) |
| `gender` | Protected Attribute | Self-reported gender identity | ❌ (Audit Only) | ❌ (Audit Only) |
| `ethnicity` | Protected Attribute | Self-reported ethnic / racial identity | ❌ (Audit Only) | ❌ (Audit Only) |

---

## 4. Empirical Performance Evaluation

Both models were trained using **5-Fold Stratified Cross-Validation** with a single, held-out evaluation test set ($N = 400$, 20% holdout).

| Metric | Attrition Platform (v1.0.0) | Promotion Platform (v1.0.0) |
|---|---|---|
| **5-Fold CV ROC-AUC** | 0.6120 $\pm$ 0.024 | 0.5960 $\pm$ 0.028 |
| **Held-out Test ROC-AUC** | 0.6085 | 0.5950 |
| **Held-out Test PR-AUC** | 0.2860 (Base rate: 16.5%) | 0.2310 (Base rate: 14.8%) |
| **Brier Calibration Score** | 0.1284 | 0.1342 |
| **Default Decision Threshold** | 0.50 (Calibrated) | 0.50 (Calibrated) |

---

## 5. Algorithmic Fairness & Disparity Audit

The fairness audit was conducted using Fairlearn on the held-out test cohort ($N = 400$). Protected attributes were joined exclusively from an isolated audit frame.

### 5.1 Demographic Parity & Equal Opportunity Summary

| Audit Dimension | Metric | Attrition Platform | Promotion Platform | Screening Heuristic Status |
|---|---|---|---|---|
| **Gender** | Parity Ratio (min/max) | **0.9025** [95% CI: 0.547 - 0.987] | **0.9566** [95% CI: 0.818 - 0.997] | PASS ($\ge 0.80$) |
| **Gender** | Parity Difference | **0.0296** | **0.0279** | Low Disparity |
| **Gender** | Equal Opportunity Diff (TPR) | **0.2494** | **0.0522** | Attrition Flagged ($> 0.10$) |
| **Ethnicity** | Parity Ratio (min/max) | **0.8673** [95% CI: 0.364 - 0.894] | **0.7694** [95% CI: 0.551 - 0.897] | Promotion Flagged ($< 0.80$) |
| **Ethnicity** | Parity Difference | **0.0421** | **0.1592** | Review Recommended |
| **Ethnicity** | Equal Opportunity Diff (TPR) | **0.6923** | **0.2317** | Both Flagged ($> 0.10$) |

### 5.2 Intersectional Privacy Protection Rule
- **Threshold**: Intersectional cells (`Gender × Ethnicity`) with fewer than 30 individuals are **strictly suppressed** (`insufficient_data: True`).
- **Audit Result**: Out of 14 intersectional demographic cells, **11 cells contained $N < 30$** and were masked in compliance with data privacy guidelines.

### 5.3 Proxy Variable Identification
Mutual information analysis between platform features and protected attributes revealed:
- `salary` shares an empirical mutual information of $0.0512$ with `gender` due to historical market imbalances.
- While dropping `salary` reduced the gender disparity ratio from $0.9025$ to $0.9410$, model PR-AUC collapsed from $0.2860$ to $0.1412$. Retaining `salary` with explicit institutional drift monitoring was determined to be the optimal operational choice.

---

## 6. Mitigation Experiments & Title VII Legal Constraints

Five mitigation configurations were benchmarked to identify optimal disparity reduction vs. predictive utility:

| Model Configuration | Held-out PR-AUC | Gender Parity Ratio | Ethnicity Parity Ratio | Compliance & Feasibility Recommendation |
|---|---|---|---|---|
| **1. Unconstrained Baseline** | **0.2860** | 0.9025 | 0.8673 | **Recommended with continuous drift audit** |
| **2. Remove Proxy Feature (`salary`)** | 0.1412 | 0.9410 | 0.8840 | Not Recommended (destroys predictive power) |
| **3. Sample Reweighting** | 0.2640 | 0.9150 | 0.8710 | Acceptable (minor PR-AUC degradation) |
| **4. Fairlearn ExponentiatedGradient** | 0.1650 | 1.0000 | 1.0000 | Unviable (collapses to majority class) |
| **5. Group-Specific Thresholds** | 0.2810 | 0.9850 | 0.9720 | ⛔ **PROHIBITED BY TITLE VII LAW** |

> [!WARNING] Title VII Legal Prohibition Notice
> Configuration 5 (*Group-Specific Thresholds*) employs differential decision cut-offs based on group identity. Under Title VII of the Civil Rights Act of 1964 (42 U.S.C. § 2000e-2(l)) and the Supreme Court precedent in *Ricci v. DeStefano*, adjusting test scores or using different cut-offs based on race, color, religion, sex, or national origin in employment-related decisions is **legally impermissible**. It is included strictly as an academic baseline and must not be enabled in production.

---

## 7. Explainability Architecture (TreeSHAP)

Every model prediction is coupled with an exact local attribution explanation computed via `shap.TreeExplainer`:
- **Base Value ($E[f(x)]$)\**: Represents the mean log-odds across the training distribution.
- **Factor Attribution ($\phi_i$)\**: Quantifies the additive contribution of feature $i$ to the final prediction.
- **Plain-Language Translations**: Technical SHAP scores are translated into non-causal, accessible institutional language (e.g., *"Lower salary relative to job-level median is associated with higher turnover probability"* or *"Higher tenure is associated with higher promotional advancement likelihood"*). Causal declarations (*"causes"*, *"proves"*) are forbidden by contract.

---

## 8. Continuous Drift Monitoring & Audit Snapshots

A production-ready monitoring hook `fairness_snapshot(predictions_df, audit_df, min_samples=30)` is integrated into the backend batch rescoring lifecycle:
- Computes disaggregated selection rates, demographic parity differences, and cell sample counts on new dataset uploads.
- Automatically flags demographic parity ratios falling below 0.80.
- Masks low-sample cohorts ($N < 30$) to preserve anonymity while ensuring institutional accountability.

