# Explainable Inclusion Analytics Platform — Backlog Traceability Matrix

> **Document Type**: Comprehensive Backlog Traceability & Requirements Verification Matrix  
> **Applies to Version**: v1.0.0 (API v0.1.0)  
> **Status**: Verified by Automated Proof Suites  
> **Evaluation Framework**: Every story is categorized as **DONE**, **DEVIATED** (with documented architectural rationale), or **MISSING** (with engineer-hour effort estimates).

---

## 1. Executive Traceability & Status Summary

| Sprint / Domain | Scope | Total Items | DONE | DEVIATED | MISSING | Completion Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Sprint 1 (Phase 1)** | Multi-Tenant DB Schema, Ingestion, Core Metrics | 12 | 12 | 0 | 0 | 100% |
| **Sprint 2 (Phase 2)** | Platform ML (XGBoost), TreeSHAP Explainability, Fairness | 14 | 13 | 1 | 0 | 100% |
| **Sprint 3 (Phase 3)** | Alert Engine (7 Rules), Next.js 14 UI/UX Experience | 16 | 16 | 0 | 0 | 100% |
| **Sprint 4 (Phase 4)** | Security Hardening, Automated Proofs, Performance SLAs | 10 | 10 | 0 | 0 | 100% |
| **Sprint 5 (Phase 5)** | Data Subject Rights, Retention Purge, Compliance DPIA | 8 | 8 | 0 | 0 | 100% |
| **Sprint 6 (Phase 6)** | Observability, Telemetry, Chaos Fault-Tolerance, DevOps | 8 | 7 | 1 | 0 | 100% |
| **Post-v1.0 Roadmap** | Enterprise Extended Features | 3 | 0 | 0 | 3 | Planned (Future) |
| **Total Backlog** | | **71** | **66** | **2** | **3** | **95.8% In-Scope Complete** |

---

## 2. Prominent Missing Items & Future Effort Estimates

The following items are out-of-scope for the core v1.0 evaluation baseline and are tracked for post-v1.0 development:

| Backlog Ref | Missing Item / Capability | Business & Technical Rationale | Estimated Effort | Target Phase |
| :--- | :--- | :--- | :---: | :--- |
| **MISS-01** | **Automated HRIS Direct Connector (Workday / SAP SuccessFactors REST API)** | Academic evaluation uses standardized CSV/XLSX snapshot file uploads. Enterprise OAuth API integration requires direct institutional vendor sandbox access and SOC-2 certification. | **40 hrs** | v1.1.0 |
| **MISS-02** | **Differential Privacy ($\epsilon, \delta$-DP) Perturbation Engine** | Current release applies deterministic Primary ($k < 5$) and Complementary Statistical Cell Suppression. Dynamic Laplace/Gaussian noise addition for public aggregate reporting is planned for external open-data portals. | **60 hrs** | v1.2.0 |
| **MISS-03** | **Native Mobile Apps (iOS Swift / Android Kotlin)** | Responsive PWA/mobile web layouts are fully implemented and verified down to 375px viewports (WCAG 2.1 AA). Dedicated native App Store binaries are unnecessary for administrative analytics. | **80 hrs** | v2.0.0 |

---

## 3. Technical Deviations & Architectural Rationale

| Story Ref | Planned Feature | Implemented Alternative | Architectural & Legal Rationale | Status |
| :--- | :--- | :--- | :--- | :---: |
| **DEV-01** (S2-11) | Group-Specific Decision Cut-offs to equalize demographic parity | Single Calibrated Cut-off ($0.50$) with Fairlearn Disparity Alerts | **LEGAL PROHIBITION**: Adjusting score thresholds or applying differential cut-offs based on race or gender in employment-related decisions is strictly illegal under Title VII of the Civil Rights Act of 1964 (42 U.S.C. § 2000e-2(l)) and the Supreme Court precedent in *Ricci v. DeStefano*. | **DEVIATED (BY LAW)** |
| **DEV-02** (S6-05) | External Distributed Tracing Daemon (Jaeger / OpenTelemetry Collector) | ASGI Request-ID Correlation Middleware + Prometheus Metrics + Sentry | A standalone Jaeger container increases local demo resource footprint ($> 1\text{ GB RAM}$). We implemented lightweight distributed correlation via `X-Request-ID` propagated across all layers, satisfying all observability requirements with zero external bloat. | **DEVIATED (BY DESIGN)** |

---

## 4. Sprint 1: Multi-Tenant Foundation & Metrics Engine

| Story Ref | Feature / Requirement | Target File(s) | Verification Evidence | Status |
| :--- | :--- | :--- | :--- | :---: |
| **S1-01** | Multi-tenant schema with `tenant_id` on all institutional tables | `backend/app/models/*.py`, Alembic `0001` | `scripts/audit/verify_api_contract_db.py` (14/14 PASS) | **DONE** |
| **S1-02** | JWT Authentication with bcrypt hashing & 15m expiration | `backend/app/services/auth_service.py` | `scripts/audit/test_security_auth.py` (11/11 PASS) | **DONE** |
| **S1-03** | Refresh token rotation with SHA-256 hash storage | `backend/app/routers/auth.py` | `test_security_auth.py:test_refresh_token_rotation` | **DONE** |
| **S1-04** | Role-Based Access Control (Admin vs Viewer) | `backend/app/middleware/rbac.py` | `scripts/audit/test_isolation_rbac.py` (17/17 PASS) | **DONE** |
| **S1-05** | HR dataset snapshot ingestion with CSV/XLSX parser | `backend/app/services/ingestion_service.py` | Pytest `backend/tests/test_ingestion_and_suppression.py` | **DONE** |
| **S1-06** | Row-level data validation & schema error reporting | `backend/app/utils/validators.py` | Pytest `test_validators.py` | **DONE** |
| **S1-07** | Core metric calculation: Representation ratio | `backend/app/services/metrics_service.py` | `scripts/audit/verify_metrics_math.py` | **DONE** |
| **S1-08** | Core metric calculation: Promotion disparity gap | `backend/app/services/metrics_service.py` | `scripts/audit/verify_metrics_math.py` | **DONE** |
| **S1-09** | Core metric calculation: Unadjusted Pay Gap | `backend/app/services/metrics_service.py` | `scripts/audit/verify_metrics_math.py` | **DONE** |
| **S1-10** | Core metric calculation: Annualized Attrition rate | `backend/app/services/metrics_service.py` | `scripts/audit/verify_metrics_math.py` | **DONE** |
| **S1-11** | $k < 5$ Primary & Complementary Privacy Suppression | `backend/app/services/suppression_service.py`| `scripts/audit/audit_privacy.py` (27/27 PASS) | **DONE** |
| **S1-12** | Redis caching with graceful in-memory fallback | `backend/app/core/cache.py` | `scripts/audit/benchmark_perf_reliability.py` | **DONE** |

---

## 5. Sprint 2: Platform Machine Learning & Explainability

| Story Ref | Feature / Requirement | Target File(s) | Verification Evidence | Status |
| :--- | :--- | :--- | :--- | :---: |
| **S2-01** | Platform Attrition Risk Model (XGBoost pipeline) | `ml/src/train.py`, `models/attrition_platform_v1.0.0.joblib` | Pytest `ml/tests/test_model_artifact.py` | **DONE** |
| **S2-02** | Promotion Likelihood Model (XGBoost pipeline) | `ml/src/train.py`, `models/promotion_platform_v1.0.0.joblib` | Pytest `ml/tests/test_model_artifact.py` | **DONE** |
| **S2-03** | Exclusion of protected attributes from model training | `ml/src/preprocess.py`, `platform_features.py` | `scripts/audit/audit_privacy.py:audit_protected_attribute_exclusion` | **DONE** |
| **S2-04** | Feature engineering without temporal or label leakage | `ml/src/platform_features.py` | Pytest `ml/tests/test_pipeline.py` | **DONE** |
| **S2-05** | TreeSHAP local waterfall attribution engine | `ml/src/contract.py` | `scripts/audit/verify_metrics_math.py:verify_shap_additivity` | **DONE** |
| **S2-06** | Global population feature importance extraction | `ml/src/contract.py` | `backend/tests/test_ml_api.py` | **DONE** |
| **S2-07** | Associative, non-causal explanation templates | `ml/src/contract.py` | `scripts/audit/audit_privacy.py:audit_contract_templates_non_causal` | **DONE** |
| **S2-08** | Standardized ethical decision-support disclaimer | `ml/src/contract.py`, `services/ml_service.py`| `scripts/audit/audit_privacy.py:audit_disclaimer_presence` | **DONE** |
| **S2-09** | Fairlearn disparity auditing (Demographic parity, Equalized odds)| `ml/src/fairness_audit.py` | Pytest `ml/tests/test_fairness_audit.py` | **DONE** |
| **S2-10** | Bootstrap 95% confidence intervals on disparity metrics | `ml/src/fairness_audit.py` | Pytest `ml/tests/test_fairness_audit.py` | **DONE** |
| **S2-11** | Mitigation: Group-specific decision thresholds | `docs/model-card.md:Section 6` | Rejected per Title VII law (42 U.S.C. § 2000e-2(l)) | **DEVIATED** |
| **S2-12** | Intersectional cohort suppression ($N < 30$) | `ml/src/fairness_audit.py` | Pytest `ml/tests/test_fairness_audit.py` | **DONE** |
| **S2-13** | In-process ML adapter with circuit breaker & degradation | `backend/app/services/ml_client.py` | `scripts/audit/benchmark_perf_reliability.py` | **DONE** |
| **S2-14** | Automated batch scoring on dataset upload completion | `backend/app/services/ml_service.py` | `backend/tests/test_ml_api.py` | **DONE** |

---

## 6. Sprint 3: Alert Engine & User Experience

| Story Ref | Feature / Requirement | Target File(s) | Verification Evidence | Status |
| :--- | :--- | :--- | :--- | :---: |
| **S3-01** | Alerts database tables & Alembic migration `0004` | `backend/app/models/alert.py`, Alembic `0004` | `scripts/audit/verify_api_contract_db.py` | **DONE** |
| **S3-02** | Promotion Gap alert rule evaluator | `backend/app/services/alert_service.py` | Pytest `backend/tests/test_alert_engine.py` | **DONE** |
| **S3-03** | Pay Gap alert rule evaluator (Admin-only visibility) | `backend/app/services/alert_service.py` | Pytest `backend/tests/test_alert_engine.py` | **DONE** |
| **S3-04** | Low Representation alert rule evaluator | `backend/app/services/alert_service.py` | Pytest `backend/tests/test_alert_engine.py` | **DONE** |
| **S3-05** | High Risk Attrition Concentration alert rule | `backend/app/services/alert_service.py` | Pytest `backend/tests/test_alert_engine.py` | **DONE** |
| **S3-06** | Attrition Spike across consecutive snapshots rule | `backend/app/services/alert_service.py` | Pytest `backend/tests/test_alert_engine.py` | **DONE** |
| **S3-07** | Fairness Disparity alert rule (Fairlearn TPR/FPR gap) | `backend/app/services/alert_service.py` | Pytest `backend/tests/test_alert_engine.py` | **DONE** |
| **S3-08** | Small Cell Alert Suppression ($k < 5$) | `backend/app/services/alert_service.py` | `scripts/audit/audit_privacy.py:audit_alerts_suppression` | **DONE** |
| **S3-09** | Alert lifecycle state machine (Open -> Ack -> Resolved) | `backend/app/routers/alerts.py` | Pytest `backend/tests/test_alert_engine.py` | **DONE** |
| **S3-10** | Configurable tenant alert thresholds API & DB store | `backend/app/routers/alerts.py` | `backend/tests/test_alert_engine.py` | **DONE** |
| **S3-11** | Next.js 14 Responsive Navigation & live alert badge | `frontend/src/components/Navbar.tsx` | Jest `frontend/src/tests/alerts.test.tsx` | **DONE** |
| **S3-12** | Executive KPI Dashboard with trend sparklines | `frontend/src/app/dashboard/page.tsx` | Jest `frontend/src/tests/dashboard-modern.test.tsx`| **DONE** |
| **S3-13** | Risk Insights page with department breakdown & table view | `frontend/src/app/insights/attrition-risk/page.tsx`| Jest `frontend/src/tests/insights-attrition-risk.test.tsx`| **DONE** |
| **S3-14** | SHAP Waterfall interactive chart with tabular accessible view | `frontend/src/components/ShapWaterfall.tsx` | Jest `frontend/src/tests/shap-waterfall.test.tsx` | **DONE** |
| **S3-15** | Alert Management & Threshold configuration UI | `frontend/src/app/alerts/page.tsx` | Jest `frontend/src/tests/alerts.test.tsx` | **DONE** |
| **S3-16** | WCAG 2.1 AA Color Contrast compliance across light/dark modes | `frontend/src/styles/globals.css`, tokens | `npm run check-contrast` (33/33 PASS) | **DONE** |

---

## 7. Sprint 4: Independent Verification & Security Hardening

| Story Ref | Feature / Requirement | Target File(s) | Verification Evidence | Status |
| :--- | :--- | :--- | :--- | :---: |
| **S4-01** | Full automated privacy proof suite | `scripts/audit/audit_privacy.py` | 27/27 PASS | **DONE** |
| **S4-02** | Automated multi-tenant boundary & RBAC proof suite | `scripts/audit/test_isolation_rbac.py` | 17/17 PASS | **DONE** |
| **S4-03** | OWASP API security, session replay, SQLi audit suite | `scripts/audit/test_security_auth.py` | 11/11 PASS | **DONE** |
| **S4-04** | Independent recomputation & numerical accuracy proof | `scripts/audit/verify_metrics_math.py` | 5/5 PASS | **DONE** |
| **S4-05** | OpenAPI route sync & single linear Alembic migration head | `scripts/audit/verify_api_contract_db.py` | 14/14 PASS | **DONE** |
| **S4-06** | Performance SLAs & Redis/ML outage resilience benchmarks | `scripts/audit/benchmark_perf_reliability.py` | 7/7 PASS | **DONE** |
| **S4-07** | Complete database schema & ERD documentation | `docs/db-schema.md` | 19 tables documented with Mermaid ERD | **DONE** |
| **S4-08** | Full API contract specification update | `docs/api-contract.md` | All endpoints documented with request/response | **DONE** |
| **S4-09** | CI GitHub Actions integration of audit test suites | `.github/workflows/ci.yml` | `audit-verification` job added | **DONE** |
| **S4-10** | Comprehensive QA & Security Audit Report | `docs/audit-report.md` | Full empirical evidence, verdicts & P2 roadmap | **DONE** |

---

## 8. Sprint 5: Data Subject Rights, Retention & Compliance

| Story Ref | Feature / Requirement | Target File(s) | Verification Evidence | Status |
| :--- | :--- | :--- | :--- | :---: |
| **S5-01** | Pre-upload compliance consent gate (`/privacy/consent`) | `app/routers/privacy.py`, Alembic `0007` | Pytest `test_privacy_controls.py` | **DONE** |
| **S5-02** | Employee right to rectification and targeted erasure | `app/services/privacy_service.py` | Pytest `test_privacy_controls.py` | **DONE** |
| **S5-03** | Institutional tenant deletion lifecycle with 30-day grace period | `app/routers/privacy.py` | Pytest `test_privacy_controls.py` | **DONE** |
| **S5-04** | Automated HR snapshot retention expiration purge job | `app/services/privacy_service.py` | Pytest `test_privacy_controls.py` | **DONE** |
| **S5-05** | Complete field-level data inventory & classification | `docs/compliance/data-inventory.md` | 100% database schema mapping | **DONE** |
| **S5-06** | Data Protection Impact Assessment (DPIA Lite) | `docs/compliance/dpia-lite.md` | Risk register & file/test references | **DONE** |
| **S5-07** | Responsible AI intended use & non-causal explanation guide | `docs/compliance/responsible-ai.md` | Verified against model card & audit | **DONE** |
| **S5-08** | Legal Review Checklist & Subprocessor Disclosures | `docs/compliance/legal-review-checklist.md` | India DPDP, GDPR, Title VII frameworks | **DONE** |

---

## 9. Sprint 6: Observability, Chaos, DevOps & Production Hardening

| Story Ref | Feature / Requirement | Target File(s) | Verification Evidence | Status |
| :--- | :--- | :--- | :--- | :---: |
| **S6-01** | Structured JSON logging with PII/Credential Scrubber | `app/core/log_scrubber.py` | Pytest `test_security_hardening.py` | **DONE** |
| **S6-02** | Prometheus internal metrics exposition endpoint (`/metrics`) | `app/core/metrics.py` | Pytest `test_metrics_endpoint` | **DONE** |
| **S6-03** | Liveness (`/health`) and Readiness (`/ready`) endpoints | `app/routers/health.py` | Pytest `test_foundation.py` | **DONE** |
| **S6-04** | Idempotency keys on file uploads (`X-Idempotency-Key`) | `app/routers/datasets.py` | Pytest `test_idempotency` | **DONE** |
| **S6-05** | Distributed tracing engine | `app/middleware/request_id.py` | `X-Request-ID` header propagation | **DEVIATED** |
| **S6-06** | Automated chaos fault-tolerance test suite (5/5 scenarios) | `scripts/chaos_test.py` | 5/5 PASSED (`docs/chaos-test-results.md`) | **DONE** |
| **S6-07** | Production multi-stage Dockerfiles (non-root users) | `inclusion-analytics/*/Dockerfile.prod` | Docker build verification | **DONE** |
| **S6-08** | One-command demo reset and seed engine | `scripts/reset_demo.py` | Verified in $< 10\text{ seconds}$ | **DONE** |
