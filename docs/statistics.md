# Statistical Methodology & Uncertainty Estimation

> **Inclusion Analytics Platform — Technical Statistics Reference**  
> *Document Version: 1.0.0 — November 2026*  
> *Target Standards: Efron & Tibshirani (1993), Benjamini & Hochberg (1995), UK GPG Guidelines*

---

## 1. Overview & Objectives

In organizational inclusion and pay equity analytics, raw point estimates (e.g., a 6.4% pay gap or an 8.2 percentage-point difference in promotion velocity) can easily mislead decision-makers when sample sizes are modest. Small demographic cohorts naturally experience wide sampling variability; a small difference may simply reflect random fluctuation rather than structural disadvantage.

To prevent over-interpretation of statistical noise while maintaining high sensitivity to genuine systemic disparities, the Inclusion Analytics platform integrates:
1. **Non-parametric Bootstrap Percentile 95% Confidence Intervals** ($B = 2{,}000$ resamples) across all 4 core equity metrics.
2. **Empirical Permutation Test $p$-values** for hypothesis testing against parity benchmarks.
3. **Four-Tier Significance Classification** (`clear`, `unclear`, `insufficient_data`, `suppressed`).
4. **Benjamini-Hochberg (BH) False Discovery Rate (FDR) Multiplicity Control** across departmental screenings.
5. **Privacy Suppression Cascades** preserving anonymity for groups under $k < 5$.

---

## 2. Non-Parametric Bootstrap Methodology

### 2.1 Resampling Scheme
For any focal demographic cohort $C_{\text{focal}}$ of size $n$ and reference cohort $C_{\text{ref}}$ of size $m$:
1. A deterministic pseudo-random number generator (`numpy.random.default_rng(seed)`) is seeded using the metric's fixed seed (default `42`) to guarantee **bit-for-bit reproducibility**.
2. We draw $B = 2{,}000$ independent bootstrap samples with replacement:
   $$C_{\text{focal}}^{*(b)} \sim \text{SampleWithReplacement}(C_{\text{focal}}, n), \quad b = 1, \dots, B$$
   $$C_{\text{ref}}^{*(b)} \sim \text{SampleWithReplacement}(C_{\text{ref}}, m), \quad b = 1, \dots, B$$
3. For each bootstrap replication $b$, the sample statistic $\theta^*(b)$ is computed:
   - **Pay Gap**: $\theta^* = \left(1 - \frac{\text{median}(S_{\text{focal}}^*)}{\text{median}(S_{\text{ref}}^*)}\right) \times 100\%$
   - **Promotion Gap**: $\theta^* = (\hat{p}_{\text{promo, focal}}^* - \hat{p}_{\text{promo, ref}}^*) \times 100\text{ pp}$
   - **Attrition Rate Difference**: $\theta^* = (\hat{p}_{\text{attr, focal}}^* - \hat{p}_{\text{attr, ref}}^*) \times 100\text{ pp}$
   - **Representation Ratio**: $\theta^* = \frac{\hat{p}_{\text{dept, focal}}^*}{p_{\text{inst, focal}}}$

### 2.2 Interval Estimation
The 95% bootstrap percentile confidence interval is defined by the 2.5th and 97.5th percentiles of the empirical bootstrap distribution $\{\theta^*(1), \dots, \theta^*(B)\}$:
$$\text{CI}_{\text{low}} = \theta^*_{(0.025)}, \quad \text{CI}_{\text{high}} = \theta^*_{(0.975)}$$

### 2.3 Why Percentile Bootstrap?
- **Distribution-Free**: Compensation distributions are heavily right-skewed, multimodal, and bounded by zero. Percentile intervals make no Gaussian normality assumption.
- **Median Invariance**: Percentile intervals are transformation-respecting and directly capture the sampling distribution of median differences.
- **Computational Efficiency**: Vectorized 2D NumPy resampling processes 2,000 bootstrap iterations in under 1.5 milliseconds per cohort, allowing on-the-fly metric recomputation across thousands of demographic cohorts.

---

## 3. Four-Tier Classification Protocol

Each metric is assigned an operational uncertainty classification:

| Classification | Condition | Dashboard Interpretation | Status Band Impact |
| :--- | :--- | :--- | :--- |
| **`clear`** | Interval completely excludes the null parity value ($\theta_{\text{null}} \notin [\text{CI}_{\text{low}}, \text{CI}_{\text{high}}]$) | Disparity is statistically clear; sampling noise is unlikely to explain the difference. | Can trigger `"action_needed"` if magnitude exceeds institutional threshold. |
| **`unclear`** | Interval includes null parity ($\theta_{\text{null}} \in [\text{CI}_{\text{low}}, \text{CI}_{\text{high}}]$) | Gap could be due to chance variation in a group of this size. | Status band is capped at `"watch"` with label `"Watch (Not clearly different)"`. |
| **`insufficient_data`** | $5 \le n < 30$ | Cohort size is too small for stable bootstrap resampling ($n < 30$). | Marked as `"insufficient_data"`. No intervals exposed. |
| **`suppressed`** | $n < 5$ or $m < 5$ | Privacy threshold breach ($k < 5$). Systematically masked. | Marked as `"suppressed"`. `ci_low`, `ci_high`, and `p_value` are strictly `None`. |

*Null Parity Values*: $\theta_{\text{null}} = 0.0$ for Pay Gap, Promotion Gap, and Attrition Difference; $\theta_{\text{null}} = 1.0$ for Representation Ratio.

---

## 4. Multiple Comparisons & False Discovery Rate (FDR)

### 4.1 The Screening Multiplicity Problem
When screening dozens or hundreds of departmental and demographic slices simultaneously, a nominal $\alpha = 0.05$ significance test across $m = 100$ independent cohorts will yield approximately 5 false positives by chance alone.

### 4.2 Benjamini-Hochberg (BH) Procedure
To control the False Discovery Rate at target $q = 0.05$:
1. For $m$ evaluated comparisons, sort empirical $p$-values in ascending order:
   $$p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$$
2. Find the largest integer $k$ such that:
   $$p_{(k)} \le \frac{k}{m} \times q$$
3. Declare all comparisons with $p_{(i)} \le p_{(k)}$ as having **`adjusted_clear`** significance.
4. If no such $k$ exists, no tests pass FDR screening, and all are classified as `unclear`.

---

## 5. Status Band Downgrade Integration

The dashboard status band logic enforces the uncertainty classification:

```mermaid
flowchart TD
    A["Observed Metric Value"] --> B{"|Disparity| >= Threshold?"}
    B -- No --> C["Status: on_track"]
    B -- Yes --> D{"Significance == 'clear'?"}
    D -- Yes --> E["Status: action_needed<br/>(Action Needed)"]
    D -- No --> F["Status: watch<br/>'Watch (Not clearly different)'"]
```

If an observed pay gap exceeds the threshold (e.g. $7.8\% \ge 5.0\%$), but the 95% confidence interval spans zero (e.g. $[-1.2\%, 9.5\%]$), the platform will **not** trigger an `"action_needed"` alert. Instead, it is classified as `"watch"` with the explicit badge **"Not clearly different"** and explanatory tooltip:
> *"The gap could be due to chance in a group this size."*

---

## 6. Alert Engine Uncertainty Gating

The automated Alert Engine applies strict gating:
1. Candidate alerts for `pay_gap`, `promotion_gap`, and `representation_low` evaluate whether the gap is clear.
2. By default (`require_clear = True`), candidate alerts whose significance is not `"clear"` are dropped before creation.
3. Candidate alert metadata stores `ci_low`, `ci_high`, `significance`, and `adjusted_significance` in the alert `scope` for complete traceability.

---

## 7. Mandatory Limitation Notice

> [!IMPORTANT]
> **Statistical significance is an exploratory screening aid, not proof of discrimination or its absence.**
> 
> - **Small cohorts ($n < 30$)** may suffer from genuine systemic inequities that cannot achieve statistical significance simply because statistical power is low. Such gaps must not be dismissed as benign.
> - **Large cohorts ($n > 1{,}000$)** will achieve statistical significance even for negligible differences (e.g., a 0.2% difference) that have minimal practical or organizational consequence.
> - **Intersectional slicing** inevitably fragments sample sizes. Always evaluate confidence intervals alongside effect sizes, qualitative employee feedback, historical promotion velocity, and institutional context.

