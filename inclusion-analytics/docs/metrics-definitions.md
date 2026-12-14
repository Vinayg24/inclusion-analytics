# Inclusion Analytics — Core Metric Definitions

This document defines the four core inclusion and equity metrics computed by the Inclusion Analytics Platform. It is written in plain language for Human Resources Business Partners (HRBPs), Diversity, Equity & Inclusion (DEI) leaders, and institutional administrators.

---

## 1. Representation Ratio

### Definition
The **Representation Ratio** evaluates whether a demographic group is proportionally represented within a specific organisational unit (such as a department or a job level) compared to their overall share in the whole institution.

$$\text{Representation Ratio} = \frac{\text{Group's Share of Unit}}{\text{Group's Share of Institution}} = \frac{N_{\text{group, unit}} \,/\, N_{\text{unit}}}{N_{\text{group, inst}} \,/\, N_{\text{inst}}}$$

### How to Interpret the Number
- **1.00 = Exact Parity**: The group's proportion in the unit matches their proportion across the institution.
- **Below 1.00 = Under-represented**: A ratio of `0.60` indicates the group represents only 60% of what would be expected based on institutional demographics (a 40% representation deficit).
- **Above 1.00 = Over-represented**: A ratio of `1.30` indicates the group is 30% more concentrated in this unit than across the institution as a whole.

### Stored Details
For full auditability, the system records:
1. `value`: The representation ratio (e.g. `0.75`).
2. `group_size`: The headcount of the group in that unit ($N_{\text{group, unit}}$).
3. `group_share`: The group's percentage in that unit (e.g. $15.0\%$).
4. `reference_value` (`inst_share`): The group's institutional benchmark percentage (e.g. $20.0\%$).
5. `unit_size`: The total headcount of the unit ($N_{\text{unit}}$).

### Worked Example
Suppose an institution has **1,000 employees**, of whom **200 are Hispanic** (institutional share = $200 / 1000 = 20.0\%$).
In the **Engineering Department**, there are **100 total employees**, of whom **10 are Hispanic** (department share = $10 / 100 = 10.0\%$).

$$\text{Representation Ratio} = \frac{10.0\%}{20.0\%} = 0.50$$

**Interpretation:** Hispanic employees in Engineering have a Representation Ratio of `0.50`, meaning Engineering has half the Hispanic representation found across the wider institution.

---

## 2. Promotion Gap

### Definition
The **Promotion Gap** measures disparity in upward mobility. It calculates the difference between the promotion rate of a specific group and the promotion rate of their peer reference group, expressed in **percentage points**.

$$\text{Promotion Rate} = \frac{\text{Number of Promoted Employees in Group}}{\text{Total Headcount in Group}}$$

$$\text{Promotion Gap} = \text{Promotion Rate}_{\text{group}} - \text{Promotion Rate}_{\text{reference}}$$

### Reference Group Configuration
By default, the reference group consists of **all other employees in that same unit combined**. For example, when evaluating Female promotion rates in Marketing, the reference group is all non-Female (Male and Non-binary) employees in Marketing.

### How to Interpret the Number
- **0.0 percentage points = Parity**: Both groups advance at identical rates.
- **Negative value = Disadvantage**: A gap of `-8.0% points` means the group was promoted at an 8 percentage point lower rate than their reference peers.
- **Positive value = Advantage**: The group was promoted at a higher rate than the reference cohort.

### Worked Example
In a department of **50 employees**:
- **Female Employees**: Headcount = 20. Number promoted = 2.
  $$\text{Female Promotion Rate} = \frac{2}{20} = 10.0\%$$
- **Reference Group (All Others)**: Headcount = 30. Number promoted = 9.
  $$\text{Reference Promotion Rate} = \frac{9}{30} = 30.0\%$$
- **Promotion Gap**:
  $$\text{Promotion Gap} = 10.0\% - 30.0\% = -20.0 \text{ percentage points}$$

**Interpretation:** Female employees in this department experience a promotion deficit of `-20.0 percentage points` relative to their peers.

---

## 3. Pay Gap (Unadjusted & Within-Job-Level)

### Definition
The **Pay Gap** calculates the percentage difference between the median pay of the reference group and the median pay of the focus demographic group. Medians are used rather than averages to ensure outliers (e.g. exceptionally high executive packages) do not distort the picture.

$$\text{Pay Gap (\%)} = \frac{\text{Median Pay}_{\text{reference}} - \text{Median Pay}_{\text{group}}}{\text{Median Pay}_{\text{reference}}} \times 100\%$$

### Two Distinct Angles
1. **Unadjusted Pay Gap (Department-Wide)**:
   - Compares the group's median salary against the reference group across the entire department, regardless of rank.
   - Identifies structural disparities caused by occupational crowding or lack of representation in higher-paying leadership roles.
2. **Within-Job-Level Pay Gap (Controlled for Level)**:
   - Evaluates the median salary strictly within the same job level (e.g. Senior Lecturer, L4 Software Engineer).
   - Identifies whether individuals performing work at equivalent responsibility levels receive equitable compensation ("equal pay for equal work").

### Missing Salary Handling
If the uploaded dataset omits salary information or if a cohort lacks compensation records, the metric is **skipped gracefully**: the value is recorded as `null` (`None`) with an explicit reason `missing_salary`. The pipeline never crashes or synthesizes fake values.

### Worked Example
Within the **Junior Analyst** level:
- Focus group (e.g. Black employees): Median salary = **\$68,000**
- Reference group (all other Junior Analysts): Median salary = **\$75,000**

$$\text{Pay Gap} = \frac{\$75,000 - \$68,000}{\$75,000} \times 100\% = \frac{\$7,000}{\$75,000} \times 100\% = 9.33\%$$

**Interpretation:** At the Junior Analyst level, Black employees earn `9.33%` less in median pay than their peer group.

---

## 4. Attrition Rate by Group

### Definition
The **Attrition Rate** measures retention and turnover velocity across demographic cohorts. It reflects the proportion of employees in a given group who departed the institution during the reporting timeframe (`attrited_flag == True`).

$$\text{Attrition Rate} = \frac{\text{Number of Leavers in Group}}{\text{Total Headcount in Group}} \times 100\%$$

The reference group attrition rate is simultaneously recorded for contextual comparison:

$$\text{Reference Attrition Rate} = \frac{\text{Number of Leavers in Reference Group}}{\text{Total Headcount in Reference Group}} \times 100\%$$

### Worked Example
In a division with **60 employees**:
- **Non-binary Cohort**: Headcount = 10, Leavers = 3.
  $$\text{Attrition Rate} = \frac{3}{10} \times 100\% = 30.0\%$$
- **Reference Cohort (Others)**: Headcount = 50, Leavers = 5.
  $$\text{Reference Attrition Rate} = \frac{5}{50} \times 100\% = 10.0\%$$

**Interpretation:** Non-binary personnel attrited at `30.0%`, which is 3x higher than the reference group's turnover rate of `10.0%`.

---

## 5. Demographic Dimensions & Intersectionality

Metrics are computed across three distinct dimensional perspectives:
1. **Gender**: Single-attribute breakdown (e.g. `Female`, `Male`, `Non-binary`).
2. **Ethnicity**: Single-attribute breakdown (e.g. `Asian`, `Black`, `Hispanic`, `White`, `Two or More Races`).
3. **Intersectional (`gender x ethnicity`)**: Compounded attribute breakdown (e.g. `Female:Asian`, `Male:Black`).

> [!IMPORTANT]
> **Intersectional Privacy Protection**:
> When cross-tabulating gender and ethnicity simultaneously, cohort sizes ($N$) shrink significantly. To prevent demographic re-identification, intersectional metrics are marked with an opt-in flag. Any reporting cohort smaller than the platform suppression threshold ($k < 5$) is systematically masked upon presentation.

---

## 6. Public Benchmarks — UK Government Gender Pay Gap vs Platform Metric

The platform integrates published reference data from the UK Government Gender Pay Gap Service (`gender-pay-gap.service.gov.uk`), established under The Equality Act 2010 (Gender Pay Gap Information) Regulations 2017.

### Mathematical Definition
Both the UK Government statutory reporting service and our platform calculate the gender pay gap using the identical mathematical formula:

$$\text{Gender Pay Gap (\%)} = \frac{\text{Men's Pay} - \text{Women's Pay}}{\text{Men's Pay}} \times 100\%$$

- **Positive Value ($> 0\%$)**: Men are paid more on average or at the median than women.
- **Zero ($0\%$)**: Complete parity in pay rates.
- **Negative Value ($< 0\%$)**: Women are paid more on average or at the median than men.

### Methodological Differences & Comparability Matrix

While the percentage formula is mathematically identical, several critical methodological differences mean that comparisons against the UK benchmark provide **macro reference context rather than like-for-like parity**:

| Dimension | UK Government Statutory Benchmark | Inclusion Analytics Platform Metric | Comparability Impact |
| :--- | :--- | :--- | :--- |
| **Pay Unit** | **Gross hourly pay rate** (ordinary pay + allowances / working hours during the snapshot pay period). | **Annual gross base salary** (FTE-equivalent annual compensation). | Hourly pay captures overtime/hourly variations; annual salary reflects base contractual pay. |
| **Population** | **Whole employer UK workforce** (all full-pay relevant employees across every UK location/site). | **Analysed dataset sample** (which may represent a specific division, faculty, campus, or department). | Employer-wide numbers blend all operational ranks, whereas platform slices isolate specific organizational scopes. |
| **Threshold** | Mandatory for employers with **250 or more employees**; voluntary for smaller organizations. | Calculated for any institution dataset meeting privacy suppression floors ($k \ge 5$). | Benchmark is weighted toward medium-to-large UK enterprises. |
| **Snapshot Date** | Fixed statutory date: **5 April** (private/voluntary) or **31 March** (public sector) annually. | **Dataset upload snapshot date** (any institutional fiscal or calendar period). | Timing differences may introduce minor seasonal compensation variances. |
| **Central Tendency** | Reports both **Median** and **Mean** hourly pay differences. | Computes both **Median** and **Mean**, with UI highlighting median for robust outlier resistance. | Directly aligned; users can toggle between Median and Mean measures in both views. |
| **Quartile Analysis** | Standard four pay quartiles (Lower, Lower Middle, Upper Middle, Top). | Granular job-level distributions (within-job-level pay gaps). | UK quartiles divide employer headcount into four equal 25% bands; platform evaluates granular hierarchy levels. |

> [!NOTE]
> **Not a Compliance Standard**:
> Benchmark distributions indicate where an institution falls relative to national and sector peer reporting distributions. Being near the national median does **not** signify the absence of internal pay discrimination, nor does it guarantee compliance with equal pay legislation.

---

## 7. Statistical Uncertainty & Confidence Intervals

Point estimates of disparity (such as a 12% pay gap or a -8 percentage point promotion gap) can be deceptive in small or medium cohorts: a small group of 15 people can show large differences by chance alone. To prevent organizational leaders from over-interpreting random noise, the platform computes empirical confidence intervals and significance classifications for every gap metric.

### 7.1 Bootstrap Percentile Method
For each metric, the platform generates **95% Bootstrap Percentile Confidence Intervals**:
1. Resamples employees with replacement within the analysed unit/cohort ($B = 2,000$ iterations by default).
2. Computes the target metric on each bootstrap resample $b \in \{1, \dots, B\}$.
3. Sorts bootstrap estimates $\hat{\theta}^*_{(1)} \le \hat{\theta}^*_{(2)} \le \dots \le \hat{\theta}^*_{(B)}$.
4. Establishes the 95% confidence interval using empirical percentiles:
   $$CI_{95\%} = \left[ \hat{\theta}^*_{(\alpha/2 \times B)}, \; \hat{\theta}^*_{((1 - \alpha/2) \times B)} \right] = \left[ \hat{\theta}^*_{(50)}, \; \hat{\theta}^*_{(1950)} \right]$$
5. A deterministic, reproducible random seed is recorded alongside every calculation (e.g., `seed = 42`).

### 7.2 Parity Benchmarks & Metric Formulas
| Metric | Point Estimate Formula | Null Parity Value ($\theta_0$) | Clear Condition |
| :--- | :--- | :---: | :--- |
| **Promotion Gap** | $\text{Rate}_{\text{group}} - \text{Rate}_{\text{ref}}$ (percentage points) | **$0.0\text{ pp}$** | $CI_{95\%}$ strictly excludes $0.0$ ($CI_{\text{low}} > 0$ or $CI_{\text{high}} < 0$) |
| **Pay Gap** | $\frac{\text{Median}_{\text{ref}} - \text{Median}_{\text{group}}}{\text{Median}_{\text{ref}}} \times 100\%$ | **$0.0\%$** | $CI_{95\%}$ strictly excludes $0.0\%$ ($CI_{\text{low}} > 0$ or $CI_{\text{high}} < 0$) |
| **Attrition Difference** | $\text{Rate}_{\text{group}} - \text{Rate}_{\text{ref}}$ (percentage points) | **$0.0\text{ pp}$** | $CI_{95\%}$ strictly excludes $0.0$ ($CI_{\text{low}} > 0$ or $CI_{\text{high}} < 0$) |
| **Representation Ratio** | $\frac{\text{Group Share}_{\text{unit}}}{\text{Group Share}_{\text{institution}}}$ | **$1.00$** | $CI_{95\%}$ strictly excludes $1.00$ ($CI_{\text{low}} > 1.0$ or $CI_{\text{high}} < 1.0$) |

### 7.3 Significance Classification
Every calculated metric is assigned one of four definitive significance states:
- `"clear"`: The 95% confidence interval strictly excludes the null parity value. The observed difference is unlikely to be explained by random sampling variability alone.
- `"unclear"`: The 95% confidence interval spans across the null parity value (e.g. $[-3.2\%, +7.1\%]$). In the UI, this is labeled with the badge **"Not clearly different"** and plain-language explanation: *"The gap could be due to chance in a group this size."*
- `"insufficient_data"`: Group headcount is below the statistical stability threshold ($N < 30$). Resampling a cohort this small produces unstable bootstrap intervals, so intervals are omitted to avoid false precision.
- `"suppressed"`: Cohort falls below the privacy suppression floor ($k < 5$) or is subject to secondary masking.

### 7.4 Multiple-Comparison Adjustment (Benjamini-Hochberg FDR)
When an institution screens dozens of departments, job levels, and demographic cuts simultaneously, standard 95% intervals will yield false positive "clear" findings purely through multiple testing.

The platform applies the **Benjamini-Hochberg (BH) False Discovery Rate (FDR)** procedure across all displayed comparisons within a dataset view:
1. Ranks all $m$ empirical two-sided p-values: $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$.
2. For target FDR $\alpha = 0.05$, identifies the largest rank $k$ satisfying:
   $$p_{(k)} \le \frac{k}{m} \alpha$$
3. Cohorts with rank $i \le k$ are designated `adjusted_significance = "clear"`; all others are `adjusted_significance = "unclear"`.

> [!IMPORTANT]
> **Screening Aid, Not Proof of Discrimination**:
> Benjamini-Hochberg adjustment is an exploratory screening aid designed to prioritize high-risk institutional units for HR review. A finding of "clear" or "adjusted_clear" does **not** prove legal or intentional discrimination, and an "unclear" finding does not prove equity.

### 7.5 Privacy Preservation Invariant
1. **Suppression Cascade**: An interval for a privacy-suppressed group ($k < 5$) is always suppressed (`ci_low = null`, `ci_high = null`, `significance = "suppressed"`).
2. **Complementary Protection**: Sibling intervals in mutually exclusive partitions are checked to guarantee that interval bounds cannot be used to reverse-engineer suppressed headcount or values.

### 7.6 Impact on Executive Status Bands & Alert Generation
- **Action Needed**: Reserved strictly for disparities that (1) breach the magnitude threshold (e.g. Pay Gap $\ge 10.0\%$, Promotion Gap $\le -5.0\text{ pp}$), **AND** (2) have `"clear"` statistical significance.
- **Watch**: Disparities that breach the magnitude threshold but have an `"unclear"` confidence interval (spanning zero/parity) are classified as `"Watch"` with the label **"Watch (Not clearly different)"**.
- **Alert Engine**: Institutional email/in-app alerts are gated to fire only on statistically clear disparities, eliminating noise alerts from small-sample fluctuation.

---

## 8. Oaxaca-Blinder Pay-Gap Decomposition

The raw (unadjusted) median pay gap compares compensation across demographic cohorts without considering differences in job roles, professional experience, education, or location. The platform provides an econometric **Oaxaca-Blinder decomposition** to separate an observed compensation gap into:
1. **The Explained Component (Endowments)**: The portion attributable to measurable differences in observable characteristics (e.g. distribution across engineering roles or senior job levels).
2. **The Unexplained Component (Coefficients / Residuals)**: The portion attributable to differences in pay rates for the same measured characteristics, plus unmeasured factors.

### 8.1 Econometric Specification & Variant
We model log-transformed annual base compensation $\ln(W)$ using Ordinary Least Squares (OLS) independently for the reference cohort $A$ (e.g., Male faculty/staff) and focal cohort $B$ (e.g., Female faculty/staff):
$$\ln(W_A) = X_A \beta_A + \varepsilon_A, \quad \mathbb{E}[\varepsilon_A | X_A] = 0$$
$$\ln(W_B) = X_B \beta_B + \varepsilon_B, \quad \mathbb{E}[\varepsilon_B | X_B] = 0$$

Where $X$ is a vector of approved explanatory covariates and an intercept.

We adopt the **Twofold Decomposition with Reference Group Wage Structure** (Oaxaca, 1973; Blinder, 1973):
$$\overline{\ln W_A} - \overline{\ln W_B} = \underbrace{(\overline{X}_A - \overline{X}_B)' \hat{\beta}_A}_{\text{Explained (Characteristics)}} + \underbrace{\overline{X}_B' (\hat{\beta}_A - \hat{\beta}_B) + (\hat{\alpha}_A - \hat{\alpha}_B)}_{\text{Unexplained (Returns \& Unmeasured Factors)}}$$

#### Why This Variant?
In institutional equity audits, the reference group represents the organization's current prevailing valuation of job roles and tenure. Applying $\hat{\beta}_A$ directly addresses the policy question: *"What would the focal cohort earn if their measured skills, roles, and experience were compensated under the reference group's existing pay structure?"*

### 8.2 Factor Grouping & Detailed Contributions
Individual categorical indicator variables (e.g. department dummies, job level dummies) are aggregated into coherent factor groups:
$$\text{Contribution}_k = \sum_{j \in \text{Group}_k} (\overline{X}_{A, j} - \overline{X}_{B, j}) \hat{\beta}_{A, j}$$
- **Role & Department**: Captures occupational segregation across technical, clinical, or academic tracks.
- **Experience & Seniority**: Captures differences in tenure, job level, or career stage.
- **Location / Geography**: Captures cost-of-living differentials across operating countries or regions (when present).
- **Education / Training**: Captures baseline degree qualifications (when present in dataset).

### 8.3 Absolute Prohibition on Protected Attributes as Covariates
> [!CAUTION]
> **Protected Attributes Invariant**:
> Demographic characteristics (`gender`, `ethnicity`, race, disability, age, religion) can **NEVER** be entered as explanatory covariates in $X$. Including demographic variables in $X$ would statistically absorb systemic disparities into the "explained" category, creating deceptive equity claims.

### 8.4 Statistical Quality Guards & Pre-flight Validation
1. **Sample Size Floor**: Requires $N_A \ge 30$ and $N_B \ge 30$. Resampling or estimating regressions on smaller cohorts is econometric malpractice.
2. **Cell Count Floor**: Every dummy category cell must contain at least 5 individuals ($k \ge 5$) across both groups. Sub-5 cells are systematically pruned or merged into reference baselines.
3. **Collinearity & Rank Deficiencies**: Regressors are screened for multicollinearity. If a category is perfectly collinear or the design matrix is rank-deficient ($rank(X'X) < p$), collinear columns are omitted with a documented audit log warning.
4. **Outlier Filtering / Winsorization**: Extreme salary outliers outside $[15{,}000, 1{,}000{,}000]$ or the 1st/99th percentiles are treated according to dataset cleaning rules.
5. **Safe Degradation**: If sample or rank guards fail, the service returns `"insufficient_data"` with structured explanation, refusing to emit unstable or hallucinated coefficients.

### 8.5 Uncertainty via Bootstrap Confidence Intervals
To avoid over-interpreting point decomposition percentages (e.g. "62% explained"):
- The platform computes **95% Bootstrap Percentile Confidence Intervals** ($B = 1{,}000$, fixed deterministic seed) for:
  * Total log wage difference.
  * Aggregate explained percentage of the gap.
  * Aggregate unexplained percentage of the gap.
  * Contribution percentage for each factor group.

### 8.6 Privacy Preservation & Zero Residual Disclosure
- Only macro-level aggregate decomposition estimates and interval bounds are returned by the API.
- Individual respondent residuals $\hat{\varepsilon}_i$, fitted values $\hat{y}_i$, and micro-level regression weights are discarded immediately and never leave the backend execution memory.

### 8.7 Capability Gating
Decomposition is available only on datasets whose capability metadata indicates `can_calculate_decomposition: true`. The dataset must contain `salary` and at least one approved explanatory attribute (`job_level`, `department`, `tenure`, or `experience_years`).

### 8.8 Mandatory Interpretive Disclaimer
Every decomposition result carries this non-negotiable honesty disclaimer:
> **"Unexplained does not mean discrimination. It reflects factors not measured in this dataset (such as specialized competencies, past performance, or shift schedules) as well as any unmeasured pay disparities."**



