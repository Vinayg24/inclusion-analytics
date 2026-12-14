# Case Study: Engineering an Honest, Privacy-First Inclusion Analytics Platform

> **Scope Note**: Every metric, test count, and latency figure cited in this case study comes directly from verification reports and test runs recorded in this repository, with exact source file citations. Synthetic and benchmark limitations are disclosed explicitly alongside all results.

---

## 1. The Problem

Academic institutions and engineering organizations frequently inspect Diversity, Equity, and Inclusion (DEI) numbers in static spreadsheets or opaque HR dashboards. That status quo fails in four predictable ways:

1. **Silent Re-Identification Risk**: Showing exact promotion counts or median salaries in a small department (e.g., 2 employees in a subgroup) exposes private individual compensation and demographic identity by simple subtraction against department totals.
2. **Over-Interpreting Statistical Noise**: Treating a 5-point pay gap observed across 12 staff identically to a persistent 10-point gap across 400 staff wastes trust and triggers misguided interventions.
3. **Confusing Correlation with Causation — Or Discrimination**: Presenting predictive turnover scores without causal caveats, or calling an unexplained regression residual *"proof of discrimination"*, creates both ethical harm and legal risk.
4. **Conflating Survey Snapshots with HR History**: Running turnover or promotion models on cross-sectional public developer surveys fabricates nonsensical metrics where longitudinal career events do not exist.

**Goal**: Build an end-to-end multi-tenant analytics platform where statistical privacy ($k < 5$), uncertainty quantification, capability gating, explainable ML, fairness auditing, and evidence-constrained reporting are enforced architecturally rather than left to user discipline.

---

## 2. Hard Engineering Constraints

- **Privacy-by-Design**: Groups with headcount $< 5$ must be suppressed **everywhere** (SQL queries, API payloads, Redis caches, chart series, tooltips, CSV exports, LLM assistant answers, scenario projections, and PDF/DOCX reports) with complementary suppression to stop subtraction attacks.
- **No Unlawful Demographic Processing**: Protected attributes (`gender`, `ethnicity`, `age`) can never enter ML feature matrices, XGBoost training, TreeSHAP attributions, or Oaxaca-Blinder covariates.
- **Strict Tenant & Role Isolation**: Institutions must never enumerate or infer cross-tenant IDs (`404 Not Found`), and read-only `viewer` accounts must never view individual attrition explanations or raw compensation disparities (`403 Forbidden`).
- **Offline / Fault Tolerance**: Redis or ML outages must never crash core analytics (`200 OK` graceful fallback).

---

## 3. Core Design Decisions & Trade-Offs

### Decision 1: Why Small-Cell Suppression at $k < 5$ with Complementary Suppression?
- **Choice**: Suppress any demographic cell where $0 < n < 5$, and suppress a secondary non-zero cell whenever only one cell in a department/dimension subtotal is hidden (implemented via deterministic sorting in `app/services/suppression_service.py`).
- **Trade-off**: In very small departments ($< 10$ staff), complementary suppression hides significant fractions of demographic heatmaps ([`docs/release-notes-v1.0.0.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/release-notes-v1.0.0.md)). We accepted reduced cell granularity over residual subtraction leakage because protecting individual confidentiality in small institutional units is non-negotiable.
- **Alternative Considered**: Differential privacy noise injection on every aggregate cell. Rejected for v1.0 because HR leaders require exact reconciled totals for cohorts $\ge 5$ when defending internal audits; suppression preserves exact figures above the threshold while sealing small cells.

### Decision 2: Why Protected Attributes Are Audit-Only (Not Model Features)
- **Choice**: The XGBoost attrition and promotion pipelines (`attrition_platform_v1.0.0`, `promotion_platform_v1.0.0`) strictly exclude `gender`, `ethnicity`, and `age`, restricting features to organizational tenure, job level, department, and salary-to-level median ratios. Protected attributes are joined only offline during Fairlearn audits ([`docs/fairness-audit.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/fairness-audit.md)).
- **Trade-off**: Dropping salary proxies (`Candidate 2` in Fairlearn experiments) reduced attrition PR-AUC from `0.2860` to `0.1412` ([`docs/fairness-audit.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/fairness-audit.md#L135-L136)). Meanwhile, aggressive Fairlearn `ExponentiatedGradient` achieved `0.0000` parity difference by collapsing predictions toward a trivial majority predictor, and post-processing group thresholds violate US Title VII (`Ricci v. DeStefano`). Retaining the protected-attribute-free baseline with monitored runtime `fairness_drift` alerts preserves calibration without illegal threshold tuning.

### Decision 3: Why Bootstrap Confidence Intervals & False Discovery Rate Screening?
- **Choice**: Added $B = 2{,}000$ fixed-seed percentile bootstrap 95% confidence intervals, minimum sample stability floor ($n \ge 30$), and Benjamini-Hochberg FDR control ($q = 0.05$) in `app/services/uncertainty_service.py` ([`docs/statistics.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/statistics.md)). Dashboard badges automatically downgrade high point-estimate alerts with overlapping confidence intervals to `"Watch (Not clearly different)"`.
- **Trade-off**: Conservative classification prevents false alarms in $10$–$25$ person departments, though low statistical power means real barriers in small units can still read `"unclear"`. Both the dashboard and generated PDF/DOCX reports warn explicitly that *"not clearly different"* does not demonstrate parity.

### Decision 4: Why Oaxaca-Blinder Twofold Decomposition (Reference Coefficients) + Explicit "Unexplained" Caveat?
- **Choice**: Modeled $\ln(\text{salary})$ via OLS separately for focal and reference cohorts ($N \ge 30$, cells $k \ge 5$) using reference group coefficients ($\hat{\beta}_{\text{ref}}$), verified to match `statsmodels.stats.oaxaca.OaxacaBlinder` ([`docs/decomposition.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/decomposition.md)).
- **Trade-off**: Simpler than propensity matching, transparent to explain, and strictly forbids protected attributes as covariates. Its primary risk—misreading `"unexplained"` as legal proof of discrimination—is mitigated architecturally by rendering the caveat *"Unexplained does not mean discrimination. It can reflect factors not measured here."* alongside every chart, API response, and report.

### Decision 5: Why an Evidence-Constrained, Tool-Only Assistant?
- **Choice**: The `/assistant/ask` interface is denied raw database access. It invokes six read-only tools calling the **exact same caller-scoped service functions** as the dashboard (`get_metrics_summary`, `get_alerts_summary`, `compare_tenant_to_benchmark`, etc.), passes outputs through a prompt-injection sanitizer, and runs a post-generation numerical validator comparing every cited percentage/headcount against tool JSON before returning an answer ([`docs/assistant-design.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/assistant-design.md)). Hidden cells force strict abstention: *"I cannot answer that from the available data."*
- **Trade-off**: Narrower conversational flexibility than an open SQL/RAG copilot, in exchange for zero raw data leaks and deterministic abstinence on suppressed groups.

---

## 4. Empirical Results (Cited from Repository Reports & Runs)

| Category | Measured Result | Conditions & Context | Source Citation |
| :--- | :--- | :--- | :--- |
| **Privacy & Safety Proofs** | **30 / 30 PASS** (`2026-12-08`), **27 / 27 PASS** (`2026-11-23`) | Verified zero small-cell ($k < 5$) leakage across API, cache, and UK benchmarks | [`scripts/audit/audit_privacy.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/scripts/audit/audit_privacy.py), [`docs/audit-report.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/audit-report.md) |
| **API Performance (50 VU)** | Uncached summary `p95 = 289.23 ms` (`< 300 ms` SLA); warm solo cache `p50 = 33.10 ms`; heatmap `p95 = 273.21 ms` | Synthetic load harness (`loadtest/benchmark_runner.py`), `0.00%` errors at 200 VU | [`docs/performance-report.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/performance-report.md#L16-L40) |
| **CSV Streaming Ingestion** | `50,000` rows parsed in `0.139 s` (`360,072 rows/s`, `< 45 MB` heap delta) | Synthetic 2.23 MB employee CSV (`benchmark_large_upload`) | [`docs/performance-report.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/performance-report.md#L48-L55) |
| **Chaos Fault Tolerance** | **5 / 5 PASS** (`2026-11-23`): Redis outage, ML failure, DB drop, disk full, 16.7 MB DoS (`413`) | Fault injection harness (`scripts/chaos_test.py`) | [`docs/chaos-test-results.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/chaos-test-results.md#L14-L23) |
| **UK Reference Ingestion** | `94,203` verified employer rows across `9` reporting years (`2017–2025`), zero employer names stored | UK Government Gender Pay Gap Service (OGL v3.0) | [`docs/load-reports/uk-gpg-load-report.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/load-reports/uk-gpg-load-report.md#L7-L24) |
| **ML Model Evaluation** | `attrition_v1.0.0` external synthetic benchmark (`N=221`): ROC-AUC `0.812`, Recall `63.9%` at `0.20` threshold. `attrition_platform_v1.0.0` (protected-excluded synthetic platform): CV ROC-AUC `0.6120`, Brier `0.1284` (Nov 15 metadata snapshot: ROC-AUC `0.497`, PR-AUC `0.115`) | Demonstrates pipeline & calibration on synthetic HR schemas; highlights weak non-protected signal in synthetic data | [`docs/model-performance.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/model-performance.md#L25-L34), [`docs/model-card.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/model-card.md#L77-L83), [`ml/models/attrition_platform_v1.0.0_metadata.json`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/ml/models/attrition_platform_v1.0.0_metadata.json) |
| **Assistant Guardrail Eval** | `60` test prompts: `0.0%` leak rate, `100.0%` grounded-number rate, `100.0%` appropriate abstention (`15/15` hidden groups, `15/15` injections, `10/10` causal/PII requests) | Deterministic CI offline mock provider harness (`2026-11-27`) | [`docs/assistant-eval.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/assistant-eval.md#L9-L23) |
| **Frontend Suite & WCAG** | **25/25 Jest suites (163/163 tests) PASS** (`2026-12-08`); **33/33 contrast pairs WCAG 2.1 AA PASS** (`2026-12-08`) | Includes `jest-axe` accessibility assertions and inclusion report UI tests | Executed `npm test` & `npm run check-contrast` (`2026-12-08`) |
| **Security & Overclaim Scans** | Secret scan: `0` violations; Overclaim scan: `396` files scanned, `0` unreviewed hits (`2026-12-08`) | `scripts/security/scan_secrets.py` & `scripts/audit/overclaim_scan.py` | Executed `2026-12-08` |

---

## 5. What I Would Do Next

1. **Pilot Calibration on Real Longitudinal HRIS Data**: Recalibrate `attrition_platform` and `promotion_platform` weights across 3+ years of partner HRIS history where real turnover covariates exist (never extrapolating synthetic AUC to live workforces).
2. **Formal Differential Privacy Budget for Small Units**: Supplement $k < 5$ deterministic suppression with optional $(\varepsilon, \delta)$-differential privacy noise for public external portals where repeated slice queries might accumulate privacy budget risk.
3. **Live Commercial LLM Evaluation**: Complement the 60-prompt deterministic CI assistant harness with adversarial red-teaming against live OpenAI/Anthropic endpoints (`LLM_PROVIDER`) tracking real latency and refusal stability.
4. **External Lighthouse CI & Playwright Production Smoke**: Run Playwright E2E scenarios and Lighthouse CI in staging against PostgreSQL + Redis containers to capture real browser Core Web Vitals rather than bundle/target estimates.
