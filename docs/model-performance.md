# Model Performance & Governance Report

**Platform**: Inclusion Analytics  
**Model Name**: Employee Attrition Risk Predictor (`attrition_v1.0.0`)  
**Audience**: Institutional Leadership, HR Business Partners, Frontend Engineering  
**Date**: November 14, 2026  
**Status**: Ready for Backend Integration & Phase 3 SHAP Pipeline  

---

## 1. What the Model Predicts

The `attrition_v1.0.0` model estimates the **probability that an individual employee will voluntarily leave the organization** within the current institutional reporting cycle.

- **Target Variable**: Voluntary turnover / resignation (`Attrition = Yes` $\rightarrow 1$, `Attrition = No` $\rightarrow 0$).
- **Output**: Calibrated risk probability score $p \in [0.0, 1.0]$.
- **Operating Context**: Proactive flight-risk detection to enable supportive retention discussions, workload rebalancing, and career development planning.

---

## 2. Performance Summary & Real Empirical Metrics

All reported figures are derived from an untouched held-out test set of 221 employees ($15\%$ stratified test split) trained on the canonical 1,470-employee benchmark dataset.

| Metric | Baseline (Logistic Reg) | XGBoost (Default 0.50) | **XGBoost (Operating 0.20)** | Meaning for HR Leaders |
|---|---|---|---|---|
| **ROC-AUC** | 0.825 | 0.812 | **0.812** | Ability to rank an employee who leaves higher than one who stays (0.5 = coin toss, 1.0 = perfect). |
| **PR-AUC (Avg Precision)** | 0.595 | 0.577 | **0.577** | Precision-Recall curve quality on the minority class (16.1% baseline). |
| **Recall (Sensitivity)** | 72.7% (CV) | 30.6% | **63.9%** | Percentage of actual departing employees correctly flagged by the model. |
| **Precision** | 35.8% (CV) | 73.3% | **40.4%** | Percentage of flagged employees who actually depart. |
| **F1 Score** | 0.480 | 0.431 | **0.495** | Harmonic mean of precision and recall. |
| **Accuracy** | 74.8% (CV) | 86.9% | **78.7%** | Overall percentage of correct predictions. |
| **Brier Score** | 0.1414 | 0.1024 | **0.1024** | Mean squared probability error (lower is better; $< 0.15$ indicates strong calibration). |

### Held-Out Test Set Confusion Matrix ($N = 221$ at Operating Threshold $0.20$):
- **True Positives (TP)**: **23** departing employees correctly identified for retention outreach.
- **False Negatives (FN)**: **13** departing employees missed by the model.
- **False Positives (FP)**: **34** non-departing employees flagged for retention outreach (safe false alarms: employees who receive helpful stay-interviews).
- **True Negatives (TN)**: **151** non-departing employees correctly identified as stable.

---

## 3. Why Accuracy Alone is Misleading

In corporate and academic workforces, voluntary turnover is inherently an **imbalanced event**:
- In our training data, only **16.1%** of employees leave in any given year, while **83.9%** remain.
- A naive, non-functional model that simply guesses *"No employee will ever leave"* achieves an impressive **83.9% accuracy**, yet its operational value is **zero**: it catches $0\%$ of departing talent!

At the default classification threshold ($0.50$), the model achieves 86.9% accuracy but catches only **30.6% of flight risks** (missing 25 out of 36 departing employees in the test set). 

By lowering the operating decision threshold to **0.20**, the model increases flight-risk recall to **63.9%**, successfully capturing more than double the number of at-risk employees while keeping precision at a respectable 40.4%.

---

## 4. Key Predictors (Permutation Importance)

Permutation importance measures how much predictive performance degrades when each feature's values are randomly shuffled. The top drivers of employee attrition in the model are:

1. **`OverTime` (+0.1527 PR-AUC drop)**: Overtime status is the single strongest predictor of employee departure, reflecting burnout and unsustainable workloads.
2. **`StockOptionLevel` (+0.0968 PR-AUC drop)**: Equity participation strongly anchors employees; unvested equity creates natural retention incentives.
3. **`EnvironmentSatisfaction` (+0.0526 PR-AUC drop)**: Low scores in physical and cultural workplace satisfaction drive early departures.
4. **`NumCompaniesWorked` (+0.0519 PR-AUC drop)**: Prior job-hopping history strongly correlates with turnover propensity.
5. **`YearsWithCurrManager` (+0.0385 PR-AUC drop)**: Empirical proof of the HR maxim that *"employees leave managers, not companies."* Early tenure with a new or mismatched manager elevates turnover risk.
6. **`JobRole` (+0.0371 PR-AUC drop)**: Sales Executives and Laboratory Technicians experience higher mobility than Research Directors and Managers.
7. **`MonthlyIncome` (+0.0368 PR-AUC drop)**: Sub-median compensation relative to peers accelerates departure.
8. **`TotalWorkingYears` (+0.0354 PR-AUC drop)**: Early-career professionals (under 5 total years) are twice as likely to transition as mid-to-senior professionals.

---

## 5. Weaknesses & Known Limitations

1. **Proxy Correlation with Age**:
   - `TotalWorkingYears` correlates with employee `Age` ($r = 0.68$).
   - `JobLevel` correlates with `Age` ($r = 0.51$).
   - While direct demographic attributes (`Age`, `Gender`) are strictly excluded from features, cumulative career years partially proxy seniority. In Phase 3, SHAP disparity audits will measure whether this creates disparate impact for older workers.
2. **Synthetic Data Origins**:
   - The dataset is synthetic and lacks real-world campus-specific dynamics (e.g., academic tenure cycles, grant funding cliffs, semester seasonality).
3. **Absence of Race / Ethnicity**:
   - The benchmark dataset contains no race or ethnicity indicators. Intersectional fairness auditing cannot be demonstrated on this dataset and must be validated on institutional tenant datasets.

---

## 6. Intended Use: Decision SUPPORT (Never Automated Decisions)

> [!CAUTION]
> **Mandatory Policy Rule**: The Inclusion Analytics Attrition Risk Predictor is strictly a **decision-support tool** for human HR leaders and department heads. It must **NEVER** be used to automate employment decisions.

### Permitted Uses:
- Conducting proactive "stay interviews" with high-risk teams.
- Diagnosing departmental burnout hotspots (e.g. chronic overtime in Engineering or Sales).
- Reviewing compensation competitiveness for critical roles.
- Designing targeted mentorship and career pathing programs.

### Strictly Prohibited Uses:
- Withholding promotions, bonuses, or compensation increases based on predicted turnover risk.
- Selecting employees for layoffs, restructuring, or role elimination.
- Automating performance evaluations or negative HR actions.

---

## 7. Frontend Integration Summary (For Dashboard & UI Planning)

For the frontend team building Phase 3 analytics drill-downs, the backend ML service provides the following output contract:

```typescript
export interface EmployeeAttritionPrediction {
  employee_id: string;
  department: string;
  job_level: number;
  /** Calibrated risk probability score between 0.0 and 1.0 */
  risk_score: number;
  /** Categorical tier for visual badge display */
  risk_band: "low" | "medium" | "high";
  /** Human-readable operational recommendation */
  recommended_action: string;
  /** Top 3 risk contributors for tooltip/detail sheet display */
  top_factors: Array<{
    feature: string;
    label: string;
    impact: "elevates_risk" | "reduces_risk";
    description: string;
  }>;
}
```

### Risk Band Thresholds:
- **Low Risk (`risk_score < 0.30`)**: Badge: Green (`On track`). Routine check-ins.
- **Moderate Risk (`0.30 <= risk_score < 0.55`)**: Badge: Amber (`Watch`). Review overtime hours, career velocity, and compensation alignment.
- **High Risk (`risk_score >= 0.55`)**: Badge: Red (`Action needed`). Prioritize 1-on-1 retention dialogue and manager alignment.

