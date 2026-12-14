# Changelog

All notable project changes are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-08

### Added
- **Multi-Tenant Core & Migrations:** Row-partitioned SQLAlchemy 2.0 relational schema managed via single linear Alembic chain (`0001` through `0010_inclusion_reports`).
- **Privacy Protection (`k < 5`):** Primary and complementary secondary cell suppression enforced server-side across metrics, exports, alerts, assistant tools, simulator projections, and reports.
- **Statistical Uncertainty & Econometrics:** 2,000-resample bootstrap percentile confidence intervals (`clear`, `unclear`, `insufficient_data` for `N < 30`), Benjamini-Hochberg FDR screening aid, and twofold OLS Oaxaca-Blinder `log(salary)` decomposition (`services/uncertainty_service.py`, `services/decomposition_service.py`).
- **Explainable ML & Fairness Auditing:** XGBoost attrition and promotion models paired with TreeSHAP feature attributions and Fairlearn `0.15.0` intersectional disparity reporting (`docs/fairness-audit.md`).
- **External Public Benchmarks:** Ingested `94,203` verified UK Gender Pay Gap records (`2017–2025`, OGL v3.0) and built capability-gated ingestion for Stack Overflow Developer Survey (`ODbL v1.0` / `DbCL v1.0`) with salted SHA-256 `SO-` pseudonymization.
- **Evidence-Constrained AI Assistant:** Provider-agnostic, tool-only assistant reusing tenant RBAC and suppression layers with circuit breaker, prompt-injection guard, and explicit `"I can't answer that from the available data"` fallback (`docs/assistant-design.md`, `docs/assistant-eval.md`).
- **Scenario Cohort Simulator:** Capability-gated discrete-time Markov/binomial headcount simulator projecting 1–10 year medians and 80% bands via Monte Carlo (`services/simulation_service.py`, `docs/simulator.md`).
- **Scheduled & On-Demand Inclusion Reports:** Server-side accessible PDF and DOCX executive reports with charts, confidence intervals, data-protection counts, methodology appendix, and optional monthly cron scheduling (`0010_inclusion_reports`).
- **Continuous Alerts & Demo Deployment:** 7 equity monitoring rules, synthetic demo seed/reset utility (`scripts/reset_demo.py`), daily GitHub Actions reset workflow (`.github/workflows/daily-demo-reset.yml`), and deployment guide (`docs/demo-deploy.md`).
- **Verification & Recruiter Documentation:** Automated privacy, tenant isolation, RBAC, auth security, metrics math, secret scan, overclaim audit suites, case study (`docs/case-study.md`), resume facts (`docs/resume-facts.md`), and interview prep (`docs/interview-prep.md`).
