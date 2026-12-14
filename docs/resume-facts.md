# Resume Facts & Verified Project Metrics

> **Strict Grounding Policy:** Every numeric figure in the summary and resume bullets below comes strictly from the verified table in Section 1. Unmeasured or unverified runtime figures remain `[N]` placeholders accompanied by the exact reproducible command.

---

## 1. Quotable Facts Table (Observed & Documented)

| Statement | Real Number | Source File | Date Measured |
| :--- | :--- | :--- | :--- |
| Full backend FastAPI & privacy integration suite | `164 passed` (`137.61 s`) | `inclusion-analytics/backend/tests/` (`pytest -q`) | 2026-12-08 |
| Frontend Jest unit & integration suite pass rate | `25 suites, 163/163 tests passed` (`29.802 s`) | `inclusion-analytics/frontend/src/tests/` (`npm test -- --watchAll=false`) | 2026-12-08 |
| ML pipeline unit & parity test suite | `35 tests passed` (`60.84 s`) | `ml/tests/` (`pytest ml/tests/ -q`) | 2026-12-08 |
| Privacy suppression (`k < 5`) & safety proof suite | `30 passed, 0 failed` | [`scripts/audit/audit_privacy.py`](../scripts/audit/audit_privacy.py) | 2026-12-08 |
| Cross-tenant isolation & RBAC matrix audit | `17 passed, 0 failed` (`16` unauthenticated endpoints verified at HTTP `401`) | [`scripts/audit/test_isolation_rbac.py`](../scripts/audit/test_isolation_rbac.py) | 2026-12-08 |
| Authentication, JWT & upload schema security audit | `11 passed, 0 failed` (`0` localStorage tokens, `0` secrets) | [`scripts/audit/test_security_auth.py`](../scripts/audit/test_security_auth.py) | 2026-12-08 |
| API contract & SQLAlchemy multi-tenant schema audit | `14 passed, 0 failed` (`15` core endpoints synchronized; linear Alembic head `0010_inclusion_reports`) | [`scripts/audit/verify_api_contract_db.py`](../scripts/audit/verify_api_contract_db.py) | 2026-12-08 |
| Statistical metrics & ML explainability math verification | `5 passed, 0 failed` (pandas/scipy independent recompute + TreeSHAP additivity) | [`scripts/audit/verify_metrics_math.py`](../scripts/audit/verify_metrics_math.py) | 2026-12-08 |
| Privacy data-control tests (consent, purge, erasure, threshold `>= 5`) | `8 passed` (`13.84 s`) | `inclusion-analytics/backend/tests/test_privacy_controls.py` | 2026-12-08 |
| Scenario cohort simulator verification suite | `8 passed` (`8.57 s`) | `inclusion-analytics/backend/tests/test_simulation.py` | 2026-12-08 |
| Design-system WCAG 2.1 AA color contrast audit | `33/33 color pairs pass` (`0` violations) | `inclusion-analytics/frontend` (`npm run check-contrast`) | 2026-12-08 |
| Codebase secret leakage scan | `0 violations` | [`scripts/security/scan_secrets.py`](../scripts/security/scan_secrets.py) | 2026-12-08 |
| UK Gender Pay Gap external benchmark dataset ingested | `94,203 verified records` (`94,207` raw rows, `4` duplicates removed, `2017-2025`, `9` years) | [`docs/load-reports/uk-gpg-load-report.md`](load-reports/uk-gpg-load-report.md) | 2026-11-23 |
| High-throughput 50k-row CSV upload ingestion benchmark | `50,000 rows in 0.139 s` (`360,072 rows/s`, `< 45 MB` heap peak) | [`docs/performance-report.md`](performance-report.md) | 2026-11-23 |
| API tail latency at 50 concurrent VUs (warm vs. uncached) | Warm cache `/metrics/summary`: `p50 = 33.10 ms`; uncached `p95 = 289.23 ms`; heatmap `p95 = 273.21 ms` | [`docs/performance-report.md`](performance-report.md) | 2026-11-23 |
| Stress stability at 200 concurrent VUs | `p95 = 564.20 ms`, `0.00%` failed requests | [`docs/performance-report.md`](performance-report.md) | 2026-11-23 |
| Chaos engineering resilience test suite | `5/5 scenarios passed` (DB down, corrupt ML artifacts, Redis fallback, invalid CSV, duplicate retries) | [`docs/chaos-test-results.md`](chaos-test-results.md) | 2026-11-23 |
| Assistant offline grounding & safety eval (deterministic mock provider) | `60 prompts evaluated`: `0.0%` privacy leak rate, `0.0%` unsupported claims, `15/15` hidden/unanswerable abstained, `15/15` prompt injections blocked | [`docs/assistant-eval.md`](assistant-eval.md) | 2026-11-27 |
| External IBM HR synthetic ML benchmark (`attrition_v1.0.0`, N=221 holdout) | ROC-AUC `0.812`, PR-AUC `0.577`, Recall `63.9%` at threshold `0.20`, Brier `0.1024` | [`docs/model-performance.md`](model-performance.md) | 2026-11-14 |
| Internal synthetic platform attrition model (`attrition_platform_v1.0.0`, N=400 holdout) | Docs CV ROC-AUC `0.6120 +/- 0.024`, holdout `0.6085`; serialized artifact ROC-AUC `0.497`, PR-AUC `0.115` | [`docs/model-card.md`](model-card.md) / [`ml/models/attrition_platform_v1.0.0_metadata.json`](../ml/models/attrition_platform_v1.0.0_metadata.json) | 2026-11-15 |
| Fairlearn `0.15.0` intersectional fairness audit (`N=400`) | Attrition Gender DP ratio `0.9025`, Eq Opp diff `0.2494` (flagged); Ethnicity Eq Opp diff `0.6923` (flagged); `11/14` intersectional cells suppressed (`N < 30`) | [`docs/fairness-audit.md`](fairness-audit.md) | 2026-11-23 |

---

## 2. Two-Line Project Summary (Grounded in Section 1)

> Multi-tenant full-stack workforce equity and explainable ML platform (FastAPI, Next.js, XGBoost + TreeSHAP) enforcing strict k < 5 group privacy suppression, bootstrap confidence intervals, Oaxaca-Blinder pay decomposition, and Fairlearn disparity auditing across synthetic HR cohorts and 94,203 UK Gender Pay Gap records. Validated across 164 backend tests, 163 frontend tests, 35 ML tests, 30 privacy proofs, 17 isolation checks, and 200-VU stress benchmarks (0.00% errors, 360,072 CSV rows/s ingestion).

---

## 3. Four Resume Bullets (Strictly Derived from Section 1)

- **Multi-Tenant Privacy & Security Architecture:** Built a row-isolated FastAPI + Next.js workforce analytics platform enforcing mandatory small-cell privacy suppression (`k < 5`) with complementary hiding, immutable SQLite/SQL audit triggers, and cookie-backed JWT RBAC, verified by `30/30` privacy proofs, `17/17` cross-tenant/RBAC isolation tests, and `11/11` auth security checks.
- **Statistical Uncertainty, Econometrics & Evidence-Constrained Assistant:** Implemented 2,000-resample bootstrap confidence intervals with Benjamini-Hochberg false discovery control, Oaxaca-Blinder log-salary decomposition, and a tool-only LLM assistant evaluated on `60` adversarial prompts (`0.0%` privacy leaks, `15/15` injection rejections, `0.0%` unsupported claims on a deterministic mock provider).
- **Explainable ML Pipeline & Transparent Fairness Auditing:** Trained XGBoost attrition and promotion models (`0.812` ROC-AUC on external synthetic benchmark `N=221`; honest `0.497–0.6085` synthetic platform holdout AUC) paired with TreeSHAP explanations and Fairlearn `0.15.0` audits flagging demographic disparities (`0.6923` attrition equal-opportunity gap) and suppressing `11/14` sparse intersectional cells (`N < 30`).
- **High-Throughput Data Engineering & Full-Stack Verification:** Engineered an async SQLAlchemy ingestion pipeline processing `50,000` CSV rows in `0.139 s` (`360,072 rows/s`, `< 45 MB` heap) alongside `94,203` UK Gender Pay Gap records (`2017–2025`), maintaining `p50 = 33.10 ms` cached summary latency, `5/5` chaos recovery scenarios, `164/164` backend pytest tests, `163/163` passing Jest tests, and `33/33` WCAG 2.1 AA contrast checks.

---

## 4. Missing Metrics (`[N]` Placeholders & Exact Reproduction Commands)

Fill these placeholders ONLY after running the corresponding command on your target environment and recording the observed output:

| Missing Metric | Placeholder Text | Exact Command to Produce It |
| :--- | :--- | :--- |
| Live Lighthouse web performance & accessibility scores | `Lighthouse scores: Performance [N]/100, Accessibility [N]/100, LCP [N] s` | `cd inclusion-analytics/frontend; npm run build; npx lhci autorun` |
| End-to-end Playwright functional spec count across all flows | `Playwright E2E suite: [N]/[N] specs passed across Desktop & Mobile Chrome` | `cd inclusion-analytics/frontend; npx playwright test` |
| Live LLM assistant eval against real OpenAI/Anthropic API | `Live LLM eval (60 prompts): [N]/60 grounded, [N]% leak rate` | `cd inclusion-analytics/backend; $env:LLM_PROVIDER="openai"; $env:OPENAI_API_KEY="<key>"; python ../scripts/audit/eval_assistant.py` |
| Stack Overflow 2024 Developer Survey public tenant ingestion count | `Ingested [N] public developer survey records via SO- pseudonymization` | `python scripts/load_stackoverflow.py --input inclusion-analytics/data/raw/survey_results_public.csv` |
| Live cloud staging latency & uptime under deployed container | `Cloud staging p95 latency: [N] ms across [N]h continuous health probe` | Deploy via [`docs/demo-deploy.md`](demo-deploy.md) then run `python loadtest/benchmark_runner.py --base-url https://<your-api-url>` |
