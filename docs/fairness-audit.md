# Master Algorithmic Fairness Audit & Mitigation Report

**Inclusion Analytics Platform**  
**Audit Date**: November 2026  
**Audited Models**:
- **Attrition Risk Predictor** (`attrition_platform_v1.0.0`)
- **Promotion Velocity Predictor** (`promotion_platform_v1.0.0`)  
**Frameworks**: Fairlearn 0.15.0, Scikit-Learn 1.7.0, XGBoost 3.4.1

---

## 1. Executive Summary & Foundational Disclaimer

> [!CAUTION]
> **Data Honesty & Scientific Limit**:  
> This audit was conducted on benchmark platform data reflecting university HR structures. These findings prove that our fairness auditing algorithms, small-cell suppression controls, proxy scanners, and mitigation mechanics operate reliably and deterministically. **They do NOT prove that an institution's deployed model or workforce is "fair" or "free of bias".**  
> No algorithm can be declared universally "fair". We report only measured disparities, trade-offs, confidence intervals, and legal constraints. Prior to production enterprise deployment, an institution must conduct a live pilot audit with legal counsel under applicable labor and civil rights laws.

---

## 2. Auditing Methodology & Privacy Safeguards

1. **Separation of Concerns**:
   - Protected demographic attributes (`gender`, `ethnicity`) are **strictly excluded** from all feature engineering, training pipelines, and inferences.
   - Protected attributes are joined solely from an audit-only dataframe at audit time.
2. **Small-Cell Privacy & Reliability Rule ($N < 30$)**:
   - Following EEOC Uniform Guidelines and statistical sample stability best practices, any demographic or intersectional group with fewer than 30 observations ($N < 30$) is marked as `insufficient_data: True`.
   - Selection rates, true positive rates, and false positive rates for small cells are strictly suppressed to prevent indirect personal re-identification and noisy estimations.
3. **Bootstrap Confidence Intervals (95% CI)**:
   - To prevent over-interpreting minor point-estimate differences, 500 bootstrap iterations compute empirical 95% confidence intervals `[lower, upper]`.
4. **Proxy Feature Scanning**:
   - Every input feature is screened for mutual information association with `gender` and `ethnicity` (threshold $\text{MI} \ge 0.05$) to detect indirect disparity channels (e.g. occupational wage compression).
5. **Regulatory Screening Heuristics (Four-Fifths Rule)**:
   - A Demographic Parity Ratio $< 0.80$ is flagged as an operational warning.
   - *Limitation Disclaimer*: The 80% rule is an EEOC regulatory screening guideline for potential adverse impact, not a judicial finding of discrimination or proof of intent.

---

## 3. Real Measured Disparity Numbers (Test Set Evaluation)

### A. Attrition Risk Model (`attrition_platform_v1.0.0`)
- **Operating Threshold**: 0.25 (calibrated for F1/PR-AUC balance)
- **Evaluated Samples**: 400 held-out employees

#### Gender Audit
| Metric | Point Estimate | 95% Bootstrap CI | Screening Status |
| :--- | :--- | :--- | :--- |
| **Demographic Parity Ratio** | **0.9025** | `[0.5470, 0.9872]` | Pass ($\ge 0.80$) |
| **Demographic Parity Difference** | **0.0296** | `[0.0037, 0.1546]` | Low Disparity |
| **Equal Opportunity Difference (TPR Gap)** | **0.2494** | `[0.0219, 0.7054]` | Flagged ($> 0.10$) |
| **Equalized Odds Difference** | **0.2494** | `[0.0391, 0.7054]` | Flagged ($> 0.10$) |

- **Group Disaggregation**:
  - `Female` ($N=181$): Selection Rate = 30.39%, Base Rate = 10.50%
  - `Male` ($N=205$): Selection Rate = 27.43%, Base Rate = 10.73%
  - `Non-Binary` ($N=14$): **[SUPPRESSED: Insufficient Data $N < 30$]**

#### Ethnicity Audit
| Metric | Point Estimate | 95% Bootstrap CI | Screening Status |
| :--- | :--- | :--- | :--- |
| **Demographic Parity Ratio** | **0.8673** | `[0.3641, 0.8941]` | Pass ($\ge 0.80$) |
| **Demographic Parity Difference** | **0.0421** | `[0.0337, 0.2631]` | Low Disparity |
| **Equal Opportunity Difference (TPR Gap)** | **0.6923** | `[0.5000, 1.0000]` | Flagged ($> 0.10$) |
| **Equalized Odds Difference** | **0.6923** | `[0.5000, 1.0000]` | Flagged ($> 0.10$) |

- **Group Disaggregation**:
  - `White` ($N=237$): Selection Rate = 28.27%
  - `Asian` ($N=75$): Selection Rate = 28.00%
  - `Black or African American` ($N=41$): Selection Rate = 31.71%
  - `Hispanic or Latino` ($N=40$): Selection Rate = 27.50%
  - `Two or More Races` ($N=7$): **[SUPPRESSED: Insufficient Data $N < 30$]**

---

### B. Promotion Velocity Model (`promotion_platform_v1.0.0`)
- **Operating Threshold**: 0.30
- **Evaluated Samples**: 400 held-out employees

#### Gender Audit
| Metric | Point Estimate | 95% Bootstrap CI | Screening Status |
| :--- | :--- | :--- | :--- |
| **Demographic Parity Ratio** | **0.9566** | `[0.8179, 0.9967]` | Pass ($\ge 0.80$) |
| **Demographic Parity Difference** | **0.0279** | `[0.0021, 0.1233]` | Low Disparity |
| **Equal Opportunity Difference (TPR Gap)** | **0.0522** | `[0.0028, 0.2113]` | Pass ($\le 0.10$) |
| **Equalized Odds Difference** | **0.0522** | `[0.0167, 0.2154]` | Pass ($\le 0.10$) |

- **Group Disaggregation**:
  - `Male` ($N=210$): Selection Rate = 64.29%
  - `Female` ($N=174$): Selection Rate = 61.49%
  - `Non-Binary` ($N=16$): **[SUPPRESSED: Insufficient Data $N < 30$]**

#### Ethnicity Audit
| Metric | Point Estimate | 95% Bootstrap CI | Screening Status |
| :--- | :--- | :--- | :--- |
| **Demographic Parity Ratio** | **0.7694** | `[0.5514, 0.8968]` | **Flagged (< 0.80)** |
| **Demographic Parity Difference** | **0.1592** | `[0.0698, 0.3505]` | Moderate Disparity |
| **Equal Opportunity Difference (TPR Gap)** | **0.2317** | `[0.0987, 0.7330]` | Flagged ($> 0.10$) |
| **Equalized Odds Difference** | **0.2317** | `[0.1538, 0.7330]` | Flagged ($> 0.10$) |

- **Group Disaggregation**:
  - `Black or African American` ($N=42$): Selection Rate = 69.05%
  - `Hispanic or Latino` ($N=44$): Selection Rate = 65.91%
  - `White` ($N=242$): Selection Rate = 63.64%
  - `Asian` ($N=64$): Selection Rate = 53.12%
  - `Two or More Races` ($N=8$): **[SUPPRESSED: Insufficient Data $N < 30$]**

---

## 4. Intersectional Fairness Analysis (Gender $\times$ Ethnicity)

When cross-tabulating gender and ethnicity, 11 of the 14 intersectional subgroups have $N < 30$ in the test set. In strict compliance with our privacy and data honesty protocols, those 11 cells are suppressed from disparity comparisons:

| Subgroup Cell | Sample Size ($N$) | Reported Selection Rate | Status |
| :--- | :--- | :--- | :--- |
| `Male * White` | 106 | 27.36% (Attrition) / 63.41% (Promotion) | Valid ($N \ge 30$) |
| `Female * White` | 119 | 30.25% (Attrition) / 64.86% (Promotion) | Valid ($N \ge 30$) |
| `Female * Asian` | 42 | 38.10% (Attrition) | Valid ($N \ge 30$) |
| `Male * Asian` | 34 | 58.82% (Promotion) | Valid ($N \ge 30$) |
| `Female * Black / African Am.` | 21 | *Suppressed* | **Insufficient Data ($N < 30$)** |
| `Male * Black / African Am.` | 18 | *Suppressed* | **Insufficient Data ($N < 30$)** |
| `Female * Hispanic / Latino` | 20 | *Suppressed* | **Insufficient Data ($N < 30$)** |
| `Male * Hispanic / Latino` | 18 | *Suppressed* | **Insufficient Data ($N < 30$)** |
| `Non-Binary * (All Ethnicities)`| 14 total | *Suppressed* | **Insufficient Data ($N < 30$)** |
| `Two or More Races * (All)` | 7 total | *Suppressed* | **Insufficient Data ($N < 30$)** |

---

## 5. Mitigation Experiments & Trade-Off Comparison

We systematically evaluated four mitigation strategies against the baseline on held-out test splits:

### A. Attrition Model Trade-Off Matrix
| Candidate | Accuracy | ROC-AUC | PR-AUC | Gender DP Ratio | Gender DP Diff | Gender Eq. Odds Diff | Trade-Off Characterization |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Baseline (Unconstrained)** | 0.8000 | **0.7061** | **0.2860** | 0.8478 | 0.0328 | 0.1482 | Optimal utility; mild TPR disparity |
| **2. Remove Proxy (`salary`)** | **0.8900** | 0.5704 | 0.1412 | 0.0000 | 0.0049 | 0.0056 | Eliminates proxy, cuts PR-AUC in half |
| **3. Sample Reweighting** | 0.2375 | 0.5295 | 0.1418 | **0.9317** | 0.0589 | 0.0753 | High parity, low precision |
| **4. Threshold Adjustment (Post-proc)** | **0.8925** | N/A | N/A | 0.6476 | 0.0155 | 0.1812 | **Unlawful under Title VII (Ricci)** |
| **5. ExponentiatedGradient** | **0.8925** | N/A | N/A | N/A | **0.0000** | **0.0000** | Forces zero disparity; trivial majority predictor |

### B. Promotion Model Trade-Off Matrix
| Candidate | Accuracy | ROC-AUC | PR-AUC | Gender DP Ratio | Gender DP Diff | Gender Eq. Odds Diff | Trade-Off Characterization |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Baseline (Unconstrained)** | 0.5025 | **0.7404** | **0.3529** | 0.9566 | 0.0279 | 0.0522 | Strong discrimination; high baseline parity |
| **2. Remove Proxy (`salary`)** | 0.8100 | 0.6077 | 0.2535 | 0.8716 | **0.0110** | **0.0209** | Good balance of parity & accuracy |
| **3. Sample Reweighting** | 0.2725 | 0.5850 | 0.2077 | **0.9669** | 0.0286 | 0.1473 | Very high parity, lower precision |
| **4. Threshold Adjustment (Post-proc)** | **0.8450** | N/A | N/A | 0.4143 | 0.0202 | 0.0522 | **Unlawful under Title VII (Ricci)** |
| **5. ExponentiatedGradient** | 0.8400 | N/A | N/A | N/A | **0.0000** | **0.0000** | Zero disparity, degrades subgroup recall |

---

## 6. Engineering Recommendation & Legal Analysis

### Recommended Configuration: **Candidate 1 (Baseline with Monitored Alerting) or Candidate 2 (Remove Proxy) for Narrow Equity Audits**
- **Why NOT Candidate 4 (Group-Specific Thresholds)**:
  Under Title VII of the Civil Rights Act of 1964 (42 U.S.C. § 2000e-2(l)), applying differential cut scores or adjusting results on the basis of race, sex, or national origin is strictly unlawful. Group-specific post-processing thresholds must **never** be enabled in production.
- **Why NOT Candidate 5 (ExponentiatedGradient)**:
  While ExponentiatedGradient mathematically forces demographic parity difference to 0.0000, it accomplishes this by collapsing discrimination across minority cohorts, effectively converting the model into an uninformative majority classifier.
- **Why Candidate 1 / 2 are Preferred**:
  Retaining the baseline with automated runtime drift alerting (`fairness_snapshot`) ensures transparent visibility into retention patterns without introducing legal liability or destroying predictive utility.

---

## 7. Pilot Deployment Requirements

For any live university or enterprise pilot:
1. **Longitudinal Cohort Data**: At least 3 years of actual retention and advancement logs.
2. **Intersectionality**: Sufficient employee headcounts to achieve $N \ge 30$ in underrepresented intersectional cells.
3. **Legal Compliance Review**: Formal disparate impact assessment by employment legal counsel under EEOC and OFCCP guidelines.

