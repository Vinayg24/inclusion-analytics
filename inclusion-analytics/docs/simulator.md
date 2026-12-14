# Workforce Representation Scenario Simulator — Technical Documentation

## 1. Overview & Purpose

The **Scenario Simulator** is a transparent, cohort-based Markov flow model that projects workforce representation over a 1 to 10 year horizon under user-adjustable policy interventions:
1. **Closing Promotion-Rate Gaps**: Closing a chosen percentage $X \in [0\%, 100\%]$ of the historical promotion rate disparity between underrepresented and reference groups.
2. **Adjusting Attrition Rates**: Shifting focal group attrition by $Y \in [-10.0, +10.0]$ percentage points (e.g. through targeted retention initiatives).
3. **Targeting Hiring Mix**: Specifying the demographic share of incoming hires across levels.

Every scenario is simulated in parallel with a **Baseline ("If Nothing Changes")** counterfactual projection using historical empirical rates estimated directly from the tenant's HR dataset.

---

## 2. What the Simulator is NOT

> [!WARNING] Mandatory Boundary Declarations
> - **NOT an Econometric Forecast**: The simulator is an exploratory planning tool for institutional leadership, **not a deterministic guarantee or legal forecast**.
> - **NOT a Machine Learning Black Box**: Zero uninterpretable deep neural nets, gradient boosted trees, or hidden weights are used. Every transition probability, equation, and parameter is visible, auditable, and grounded in observed institutional counts.
> - **NOT Individual-Level Surveillance**: Projections operate solely on aggregated cohort headcounts by job level. No individual employee records, names, or micro-identities are stored, processed, or exposed.
> - **NOT Causal Proof**: Simulating that "Closing 50% of the promotion gap reaches 35% representation in 6 years" assumes constant hiring demand, stable external labor markets, and fixed turnover base rates.

---

## 3. Mathematical Cohort Model

### 3.1 Job Level Structure & Cohort Definition
The workforce is partitioned into ordered job levels:
$$\mathcal{L} = \{L_1, L_2, \dots, L_K\}$$
where $L_1$ is the entry/junior rank and $L_K$ is the highest executive/senior rank.

For a demographic dimension (e.g. gender or ethnicity) with focal group $f$ and reference group $r$, let $H_{j,g}(t)$ denote the active headcount in job level $L_j$ for group $g \in \{f, r\}$ at time $t \in \{0, 1, \dots, T\}$.

### 3.2 Parameter Estimation from Institutional History
From the tenant's empirical dataset, the service calculates:
1. **Historical Promotion Rate**:
   $$p_{j,g} = \frac{\text{Promoted Count in } (L_j, g)}{\text{Total Active in } (L_j, g)}$$
   Suppressed if cell size $< 5$.
2. **Historical Attrition Rate**:
   $$a_{j,g} = \frac{\text{Attrited Count in } (L_j, g)}{\text{Total Active in } (L_j, g)}$$
   Suppressed if cell size $< 5$.
3. **Historical Hiring Allocation**:
   $$h_{j,g} = \frac{\text{Recent Hires in } (L_j, g)}{\text{Total Recent Hires in } L_j}$$

When sample sizes are small, standard errors are reported:
$$\text{SE}(p) = \sqrt{\frac{p(1-p)}{n}}$$

### 3.3 Scenario Parameter Adjustments
Given user inputs:
- $\Delta_{\text{promo}} \in [0, 100]\%$ (promotion gap closure):
  $$p_{j,f}' = p_{j,f} + \frac{\Delta_{\text{promo}}}{100} \cdot \max(0, p_{j,r} - p_{j,f})$$
- $\Delta_{\text{att}} \in [-10, +10]\%$ (attrition shift in percentage points):
  $$a_{j,f}' = \text{clamp}\left(a_{j,f} + \frac{\Delta_{\text{att}}}{100}, 0.01, 0.95\right)$$
- $h_{\text{target}} \in [0, 100]\%$ (focal hiring share target):
  $$h_{j,f}' = \frac{h_{\text{target}}}{100}, \quad h_{j,r}' = 1 - h_{j,f}'$$

### 3.4 Monte Carlo State Transitions
In each simulation trial $m \in \{1, \dots, N\}$ (default $N=500$, seed $S$):
For each year $t = 0, \dots, T-1$ and level $j = 1, \dots, K$:
1. **Departures**:
   $$D_{j,g}(t) \sim \text{Binomial}\left(H_{j,g}(t), a_{j,g}\right)$$
2. **Promotions** (from $L_j$ to $L_{j+1}$ for $j < K$, among non-departing staff):
   $$P_{j,g}(t) \sim \text{Binomial}\left(H_{j,g}(t) - D_{j,g}(t), p_{j,g}\right)$$
3. **Vacancies & Replacement Hiring**:
   Total departures create replacement hiring openings $V_j(t) = D_{j,f}(t) + D_{j,r}(t)$.
   Hires entering level $j$:
   $$\text{Hires}_{j,f}(t) \sim \text{Binomial}\left(V_j(t), h_{j,f}\right), \quad \text{Hires}_{j,r}(t) = V_j(t) - \text{Hires}_{j,f}(t)$$
4. **Headcount Evolution**:
   $$H_{j,g}(t+1) = H_{j,g}(t) - D_{j,g}(t) - P_{j,g}(t) + P_{j-1,g}(t) + \text{Hires}_{j,g}(t)$$
   (where $P_{0,g} = 0$).

### 3.5 Uncertainty Bands (80% Confidence Interval)
Across $N$ Monte Carlo paths, overall and level-specific representation is evaluated:
$$\text{Representation}(t) = \frac{\sum_j H_{j,f}(t)}{\sum_j [H_{j,f}(t) + H_{j,r}(t)]}$$
The simulator extracts:
- **Median ($p_{50}$)**: 50th percentile across simulation trials.
- **80% Band Lower ($p_{10}$)**: 10th percentile trial path.
- **80% Band Upper ($p_{90}$)**: 90th percentile trial path.

---

## 4. Privacy & Disclosure Controls

1. **Small Cell Threshold ($k < 5$)**: If projected headcount in any cell is $< 5$, the number is suppressed (`null`, `suppressed: true`).
2. **Input Rate Suppression**: Groups with insufficient observed counts ($n < 5$) are excluded from rate estimation and recorded in `"not_modelled"`:
   ```json
   {
     "group": "Native American",
     "reason": "Observed headcount (n=2) below suppression threshold (k=5); rates cannot be reliably estimated without privacy leakage."
   }
   ```
3. **Purely Parameterized URLs**: Sharing a scenario transmits only input parameters in the query string (e.g. `?promotion_gap_closure=50&attrition_delta=-2&years=5`), never underlying employee data.

---

## 5. Capability Gating

Scenario simulation requires longitudinal event history (promotion and departure flags).
- **Supported Datasets**: Synthetic institutional demo data, enterprise HRIS pilot data (`can_calculate_promotion: true`, `can_calculate_attrition: true`).
- **Gated Datasets**: Cross-sectional public survey datasets (e.g. Stack Overflow developer survey) lack longitudinal progression tracking. Calling `/simulate` on public survey datasets returns `400 Bad Request` with `SIMULATION_CAPABILITY_GATED`.
