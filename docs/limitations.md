# Inclusion Analytics — System Limitations & Boundary Declarations

This document provides a transparent, unvarnished disclosure of the theoretical, statistical, legal, and operational limits of the Inclusion Analytics platform.

---

## 1. Synthetic and Benchmark Data Disclosures

> [!WARNING] Synthetic Data Boundary
> The Platform ML models (`attrition_platform_v1.0.0` and `promotion_platform_v1.0.0`), baseline fairness audits, and performance benchmarks were trained and evaluated on **synthetic platform data** generated from university workforce parameter distributions (derived from public enterprise HR benchmarks).
>
> **What This Proves**:
> - The end-to-end mathematical correctness of the feature transformation pipelines.
> - The algorithmic integrity of the SHAP additivity calculations and waterfall breakdowns.
> - The functional operation of small-cell privacy suppression and multi-tenant isolation.
>
> **What This CANNOT Claim**:
> - We **cannot** claim that the model has high real-world accuracy on an unseen institution's physical workforce without fine-tuning or recalibration on that institution's historical HRIS data.
> - We **cannot** claim that any real-world university deployment is objectively "fair" or "unbiased" based on these synthetic benchmarks.

---

## 2. Statistical Correlation vs. Causation

> [!IMPORTANT] Legal & Methodological Invariant
> Machine learning models detect **statistical associations** in observational historical data; they **do not prove causality**.

- **No Causal Inferences**: If an explanation indicates that *"Compensation below job-level median is statistically associated with higher turnover probability"*, this means individuals with that compensation profile historically exhibited higher turnover in the dataset. It does **not** mean that increasing that specific employee's salary will guarantee retention, nor that the salary was the primary cause of departure.
- **Forbidden Terminology**: The platform's automated language generation engine strictly prohibits causal verbs (*"because"*, *"caused by"*, *"drives attrition because"*, *"leads to"*). All plain-language summaries use explicitly correlational vocabulary (*"is associated with"*, *"correlates with"*, *"observed alongside"*).
- **Decision-Support Status**: The platform is explicitly a **decision-support tool, not an automated decision-maker**. Individual predictions are indicators for HR partners to initiate human conversations and supportive retention reviews, never automated employment actions.

---

## 3. Algorithmic Fairness & Impossibility Theorems

- **The Impossibility Theorem of Machine Learning Fairness**: Multiple definitions of fairness (Demographic Parity, Equalized Odds, Predictive Parity / Calibration) are mathematically mutually incompatible whenever base rates of the target variable differ across groups (Kleinberg et al., 2016; Chouldechova, 2017).
- **Four-Fifths Rule as a Screening Heuristic Only**: The 80% (four-fifths) demographic parity ratio is derived from the EEOC Uniform Guidelines on Employee Selection Procedures. It serves as an automated administrative flag to prompt qualitative review. Meeting the four-fifths ratio **does not constitute legal immunity**, nor does a ratio below 80% constitute proof of illegal disparate impact under Title VII.
- **Intersectional Sample Size Constraints**: Auditing intersectional cohorts (e.g., Hispanic Women in STEM departments) frequently encounters sample size shortages ($n < 30$). To prevent misleading statistical claims and protect individual privacy, the platform marks small intersectional cells as *"Insufficient Data"* rather than presenting volatile, uncalibrated disparities.

---

## 4. Privacy & Disclosure Control Limits

- **Small-Cell Suppression ($n < 5$)**: The system suppresses demographic cohorts with fewer than 5 individuals. While this significantly mitigates re-identification risks, highly specialized departments with unique seniority or compensation structures may still pose background-knowledge re-identification risks in very small institutions.
- **Differential Privacy**: The current platform implements k-anonymity-style suppression and secondary subtraction masking. It does not currently inject differential privacy Laplace or Gaussian noise into model outputs.

---

## 5. Public Survey Benchmark Data vs. Institutional HR Records

The platform supports public benchmark surveys (specifically the Stack Overflow Annual Developer Survey under the Open Database License v1.0). Users must understand the critical structural distinctions between external survey datasets and enterprise HRIS snapshots:

- **Cross-Sectional vs. Longitudinal Structure**: Public survey data is cross-sectional: it captures respondents at a single moment in time. It does **not** track individual employee career trajectories across evaluation cycles. Consequently, **Promotion Gap** and **Attrition Rate** metrics are mathematically undefined and strictly disabled (`can_calculate_promotion: false`, `can_calculate_attrition: false`).
- **Voluntary Self-Selection Bias**: Survey respondents choose voluntarily whether to participate. This introduces known self-selection bias: tech enthusiasts, actively dissatisfied job seekers, and developers from specific online communities are disproportionately represented compared to a true random sample of enterprise technical personnel.
- **Self-Reported Compensation**: Survey compensation is self-reported, unverified by institutional payroll, and converted to annual USD estimates using fixed exchange rates. To mitigate reporting exaggeration and joke submissions, the platform applies winsorization (clamping at the 1st and 99th percentiles) and hard outlier bounds ($15,000–$1,000,000).
- **Prohibition on Automated ML Scoring**: Cross-sectional public survey respondents are external individuals who have not consented to enterprise workforce surveillance. Running automated attrition risk scoring or local SHAP explanations on public survey benchmark datasets is strictly blocked by platform capability gating (`can_run_ml: false`).

---

## 6. UK Government Gender Pay Gap Reference Benchmarking Limitations

The platform enables institutions to compare internal pay gaps against national and industry distributions published under the UK Equality Act 2010 (Gender Pay Gap Information) Regulations 2017. Users must evaluate these comparisons with full awareness of the structural differences between statutory public datasets and institutional snapshots:

- **Metric Scope: Gross Hourly Rate vs. Annual Base Salary**: UK statutory regulations measure the percentage difference in *gross hourly pay* received during a designated pay period (including ordinary pay and certain allowances, excluding overtime). In contrast, the platform's internal pay gap is calculated on *annual base salary*. Differences in bonuses, part-time hours, or variable pay may cause divergence.
- **Whole-Employer vs. Departmental Cohorts**: UK statutory submissions represent aggregate figures across all UK operations of organizations with 250+ employees. An institution comparing a single department, faculty, or subset against national benchmarks must recognize that macro industry medians smooth across vast role diversities not directly comparable to localized business units.
- **Snapshot Date Discordance**: UK public regulations enforce fixed annual snapshot dates (31 March for public authorities, 5 April for private/voluntary employers). Uploaded institutional HR files may reflect different calendar periods or fiscal year boundaries.
- **No Equal Pay Invariance**: A gender pay gap is not an equal pay audit. The UK statutory benchmark reflects aggregate distribution of men and women across all levels of seniority, not whether men and women are receiving equal pay for equal work. Aligning with or exceeding the UK national median does not demonstrate compliance with equal pay laws or the absence of systemic pay disparities.

---

## 7. Statistical Significance & Confidence Interval Limitations

To prevent over-interpreting small sample noise, the platform computes 95% bootstrap percentile confidence intervals and applies Benjamini-Hochberg False Discovery Rate (FDR) adjustments across comparisons. Users must observe these critical methodological boundaries:

- **Screening Aid, Not Proof of Discrimination**: Statistical significance is an exploratory screening aid, not legal or causal proof of discrimination or its absence.
- **Small Cohorts ($n < 30$)**: Small cohorts have wide sampling variance. Genuine systemic inequities may fail to achieve statistical significance simply because statistical power is inadequate in modest groups. An "unclear" classification does not prove that no disparity exists.
- **Large Cohorts ($n > 1{,}000$)**: In massive employee cohorts, even negligible disparities (e.g. 0.2%) can achieve statistical significance despite having minimal practical consequence. Always inspect effect sizes and confidence interval bounds alongside significance labels.
- **Multiple Comparison False Discovery Rate**: Benjamini-Hochberg adjustment controls the expected proportion of false discoveries across multiple simultaneous departmental screenings at $\alpha = 0.05$. It does not provide individual family-wise error rate guarantees.
- **Non-Parametric Bootstrap Bounds**: The percentile bootstrap assumes that the empirical cohort sample is representative of the underlying generating process. Selection biases in voluntary surveys or non-random missingness cannot be corrected by resampling alone.

---

## 8. Oaxaca-Blinder Pay-Gap Decomposition Limitations

The platform includes an econometric twofold Oaxaca-Blinder decomposition separating pay gaps into observable endowments (explained) and residual returns/intercept differences (unexplained). Users must interpret these findings within strict econometric boundaries:

- **"Unexplained" Does Not Mean Discrimination**: An unexplained pay gap indicates that the observed disparity cannot be accounted for by the specific measured covariates included in the model (e.g. role, level, tenure). It may reflect unmeasured legitimate productivity factors (specialized certifications, performance history, niche technical skills, market premia for specific sub-disciplines), unobserved institutional dynamics, or potential compensation bias. It is a diagnostic prioritization tool for qualitative review, not proof of discrimination.
- **Reference Coefficient Sensitivity**: The decomposition utilizes the reference/majority cohort's wage coefficients ($\hat{\beta}_{\text{ref}}$) as the benchmark compensation structure. Different weighting choices (e.g. pooled model or focal group weights) would yield different numerical splits between explained and unexplained components.
- **Cross-Sectional Endogeneity & Covariate Conditioning**: Covariates included in the model (such as `job_level` or `department`) may themselves be outcomes of historical promotion disparities or occupational sorting. Conditioning on post-treatment or intermediate outcomes can underestimate the true structural disparity (often termed "bad controls" in labor economics).
- **Minimum Sample Size Floor ($N \ge 30$)**: Econometric decomposition requires adequate degrees of freedom to avoid overfitting and collinearity. Cohorts with fewer than 30 employees or cells with fewer than 5 observations are suppressed to prevent volatile estimates and re-identification.
- **Observational Data Only**: Like all observational econometric regressions, OLS estimates indicate statistical associations under the specified functional form, not causal mechanisms.

---

## 10. Natural-Language Metrics Assistant Limitations

The natural-language metrics assistant (`/assistant/ask`) is an AI decision-support interface governed by strict technical boundaries:

- **Evidence-Bound Generative Scope**: The assistant is strictly evidence-constrained and tool-use only. It cannot generate answers beyond the specific aggregate metric queries supported by its 6 read-only tools. It cannot browse the internet, access private institutional policies, or evaluate unmeasured qualitative workplace conditions.
- **Strict Abstention on Suppressed Cohorts**: Under platform privacy suppression ($k < 5$), demographic cells with fewer than 5 staff are completely redacted. The assistant cannot estimate, infer, or algebraically reconstruct these cells and will explicitly state *"I cannot answer that from the available data"*.
- **Absence of Individual-Level Context**: The assistant has zero individual employee endpoints. It cannot assess why a specific employee left or whether an individual should be promoted, and will refuse all requests for individual employment advice.
- **Statistical Association Only**: The assistant cannot prove causality or discrimination. All disparities are reported as statistical patterns in observational historical snapshots.
- **External Provider Latency & Circuit Breaker**: When configured with commercial LLM providers, network outages or rate limits trip the circuit breaker after 3 failures (60-second recovery timeout), returning a calm fallback message while dashboard analytics remain fully operational.

---

## 11. Scope & Legal Disclaimer

The Inclusion Analytics platform and its accompanying documentation do not constitute legal advice. Employment discrimination laws vary across jurisdictions (e.g., US Title VII, ADEA, ADA; UK Equality Act 2010; EU AI Act). Organizations deploying this software must consult qualified labor and employment legal counsel to establish institutional validation, adverse impact defense protocols, and employee notification standards.
