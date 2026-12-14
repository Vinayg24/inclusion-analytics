# Oaxaca-Blinder Pay-Gap Decomposition

## 1. Overview & Purpose

The **Oaxaca-Blinder decomposition** is an econometric methodology originally developed by Ronald Oaxaca (1973) and Alan Blinder (1973) to analyze outcome disparities between two demographic groups.

In **Inclusion Analytics**, the decomposition divides an observed median/mean pay disparity into two distinct components:
1. **Explained Component (Endowments)**: The portion of the pay gap attributable to measurable, legitimate workforce covariates included in the model (e.g. experience years, organizational level, departmental role, education).
2. **Unexplained Component (Residual & Coefficients)**: The remaining disparity arising from differences in compensation returns to those characteristics plus any unmeasured factors, structural dynamics, or compensation differences.

> [!IMPORTANT] Mandatory Interpretive Disclaimer
> **Unexplained does not mean discrimination.**
> An unexplained pay gap indicates that the observed disparity cannot be accounted for by the specific measured covariates included in the model. It may reflect unmeasured legitimate productivity factors (e.g. specialized technical certifications, past performance ratings, market demand for niche sub-skills), non-cognitive skills, unobserved institutional dynamics, or potential compensation bias. It is a diagnostic starting point for qualitative compensation reviews, never self-executing legal proof of discriminatory intent.

---

## 2. Mathematical & Econometric Formulation

### 2.1 Model Specification
Log-linear wage equations are estimated via Ordinary Least Squares (OLS) separately for the **Reference Group** ($R$) and the **Focal Group** ($F$):

$$\ln(W_R) = X_R \beta_R + \varepsilon_R$$

$$\ln(W_F) = X_F \beta_F + \varepsilon_F$$

where:
- $\ln(W)$ is the natural logarithm of annual base salary ($W \in [\$15{,}000, \$1{,}000{,}000]$).
- $X$ is the design matrix of explanatory covariates (including intercept $\alpha$).
- $\beta$ is the vector of estimated OLS coefficients.
- $\varepsilon$ is the idiosyncratic error term with $E[\varepsilon] = 0$.

### 2.2 Twofold Decomposition with Reference Coefficients
Because OLS residuals have mean zero ($\overline{\ln(W)} = \overline{X}' \hat{\beta}$), the mean log salary differential is:

$$\Delta \overline{\ln(W)} = \overline{\ln(W)}_R - \overline{\ln(W)}_F = \overline{X}_R' \hat{\beta}_R - \overline{X}_F' \hat{\beta}_F$$

In Inclusion Analytics, we employ the **Twofold Decomposition with Reference Group Benchmark Weights** ($\Omega = I$):

$$\Delta \overline{\ln(W)} = \underbrace{(\overline{X}_R - \overline{X}_F)' \hat{\beta}_R}_{\text{Explained (Endowments)}} + \underbrace{\left[ \overline{X}_F' (\hat{\beta}_R - \hat{\beta}_F) + (\hat{\alpha}_R - \hat{\alpha}_F) \right]}_{\text{Unexplained (Coefficients \& Intercept)}}$$

#### Why Reference Coefficients ($\hat{\beta}_R$)?
1. **Benchmark Standard**: Using the majority or reference cohort's compensation coefficients asks: *"What would the pay gap be if the focal group were compensated according to the exact same wage structure as the reference group?"*
2. **Intuitive Additivity**: The explained portion decomposes directly into additive factor-group contributions:
   $$\text{Explained}_k = \sum_{j \in \text{Factor } k} (\overline{X}_{R,j} - \overline{X}_{F,j}) \hat{\beta}_{R,j}$$
3. **Equivalence**: Yields exact numerical equivalence to `statsmodels.stats.oaxaca.OaxacaBlinder(..., two_fold_type="self_submitted", submitted_weight=1.0)`.

### 2.3 Percentage Conversion
To render results intuitive to non-statistician HR leaders, log differences are converted to percentage disparities:

$$\text{Total Gap}_{\%} = \left( e^{\Delta \overline{\ln(W)}} - 1 \right) \times 100\%$$

$$\text{Explained}_{\%} = \frac{\Delta \overline{\ln(W)}_{\text{explained}}}{\Delta \overline{\ln(W)}} \times \text{Total Gap}_{\%}$$

$$\text{Unexplained}_{\%} = \frac{\Delta \overline{\ln(W)}_{\text{unexplained}}}{\Delta \overline{\ln(W)}} \times \text{Total Gap}_{\%}$$

$$\text{Factor Contribution}_{\%, k} = \frac{\text{Explained}_k}{\Delta \overline{\ln(W)}} \times \text{Total Gap}_{\%}$$

---

## 3. Statistical Guards & Invariants

| Guard / Rule | Requirement | Behavior If Violated |
| :--- | :--- | :--- |
| **Protected Attributes Invariant** | `gender`, `ethnicity`, `race`, `sex` strictly forbidden as covariates. | Raises `ProtectedAttributeViolationError` (HTTP 400). |
| **Minimum Cohort Size ($N$)** | Both focal and reference cohorts must satisfy $N \ge 30$. | Returns `status="insufficient_data"`, `is_sufficient_sample=false`. |
| **Small-Cell Category Suppression ($k$)** | Any categorical dummy level with fewer than 5 rows across the dataset is pruned. | Category cell dropped from design matrix to prevent re-identification. |
| **Zero Residual Disclosure** | No individual residuals, fitted values, or row-level predictions are ever returned. | Enforced by schema isolation and test assertions. |
| **Extreme Outlier Filtering** | Salaries outside $[\$15{,}000, \$1{,}000{,}000]$ are pruned. | Outlier rows excluded prior to model fitting. |
| **Collinearity & Rank Deficiency** | Singularity in $(X'X)$ handled via Moore-Penrose pseudoinverse (SVD). | Model converges gracefully without matrix inversion errors. |
| **Capability Gating** | Dataset must have `can_calculate_decomposition: true` in profile. | Returns HTTP 400 with `status="not_supported"`. |

---

## 4. Uncertainty Estimation (Bootstrap CIs)

The service estimates 95% confidence intervals for total gap, explained portion, unexplained remainder, and all factor groups using a non-parametric percentile bootstrap:
- **Resampling Procedure**: Independent cohort-preserving resampling with replacement ($B = 1{,}000$, configurable).
- **Deterministic Seeding**: Uses fixed integer seed (`seed=42` by default) ensuring reproducible scientific evaluation.
- **Percentile Bounds**:
  $$\text{CI}_{95\%} = \left[ \hat{\theta}^*_{(0.025)}, \; \hat{\theta}^*_{(0.975)} \right]$$

---

## 5. User Interface & Accessibility

The decomposition view is integrated into the Pay Gap Drilldown page under the **"Why is there a gap?"** tab:
1. **Waterfall Chart**: Displays total gap $\to$ individual factor contributions $\to$ unexplained remainder.
2. **Error Bar Whiskers**: Overlays 95% confidence intervals directly onto each bar.
3. **SVG Patterns + High Contrast**: Uses distinct textures (`diagonal-stripes`, `cross-hatch`, `dots`, `solid`) alongside accessible color tokens so information is never conveyed by color alone.
4. **View as Table Toggle**: Instant toggle between visual waterfall and an accessible data table.
5. **Assumptions Drawer**: Transparently lists all covariates included in the model, sample sizes, $R^2$ diagnostics, and confirmed blocked protected attributes.
6. **Screen Reader Accessible**: Fulfills WCAG 2.1 AA with `role="img"` and descriptive `aria-label`.

