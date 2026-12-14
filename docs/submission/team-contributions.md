# Explainable Inclusion Analytics Platform — Team Contributions Matrix

> **Document Type**: Project Governance & Individual Contribution Matrix  
> **Applies to Version**: v1.0.0  
> **Status**: Official Project Submission Document  
> **Instructions for Evaluators**: This document details the architectural division of labor and technical ownership across the engineering lifecycle.

---

## 1. Executive Work Allocation Overview

```
+---------------------------------------------------------------------------------------------------+
| Module / Domain               | Primary Ownership     | Supporting Roles      | Key Deliverables  |
+---------------------------------------------------------------------------------------------------+
| 1. System Architecture & DB   | Backend Architect     | DevOps / Full-Stack   | DB Schema, Alembic|
| 2. Backend & Security Core    | Security Engineer     | Backend Architect     | Auth, RBAC, Scrubber|
| 3. ML Engine & Explainability | Data Scientist / MLE  | Compliance Lead       | XGBoost, TreeSHAP |
| 4. Frontend & User Experience | Frontend Lead         | Accessibility Auditor | Next.js 14, UI/UX |
| 5. Testing, Chaos & Quality   | QA / Reliability Lead | Security Engineer     | 108 Tests, Chaos  |
| 6. Compliance & Documentation | Technical Writer      | Full Team             | DPIA, Model Card  |
+---------------------------------------------------------------------------------------------------+
```

---

## 2. Detailed Technical Ownership by Team Member

### Member 1: Backend Engineering & Multitenancy Lead
* **Name / Student ID**: `[PLACEHOLDER: Team Member 1 Name & Roll Number]`
* **Role**: Backend Architect & Relational Data Specialist
* **Primary Responsibilities**:
  * Designed the 19-table PostgreSQL relational schema and multi-tenant isolation model (`tenant_id` foreign key scoping).
  * Authored 7 linear Alembic migration scripts (`0001_initial_schema` through `0007_privacy_and_data_controls`).
  * Engineered asynchronous metric calculation pipeline (`metrics_service.py`) for representation ratios, pay gaps, and promotion velocity.
  * Implemented primary ($k < 5$) and complementary (secondary) mathematical cell suppression algorithm (`suppression_service.py`).
  * Built background job tracker and stale-task watchdog (`job_tracker.py`).
* **Key Files Owned**:
  * `inclusion-analytics/backend/app/models/*.py`
  * `inclusion-analytics/backend/app/services/metrics_service.py`
  * `inclusion-analytics/backend/app/services/suppression_service.py`
  * `inclusion-analytics/backend/app/services/ingestion_service.py`

---

### Member 2: Machine Learning & Explainable AI (XAI) Lead
* **Name / Student ID**: `[PLACEHOLDER: Team Member 2 Name & Roll Number]`
* **Role**: Machine Learning Engineer & Algorithmic Fairness Specialist
* **Primary Responsibilities**:
  * Designed Scikit-learn pipelines with `XGBoostClassifier` for Attrition Risk (`v1.0.0`) and Promotion Likelihood (`v1.0.0`).
  * Enforced strict feature quarantine (quarantining `gender`, `ethnicity`, and demographic attributes from inference).
  * Built the local explanation engine using polynomial-time `shap.TreeExplainer` for waterfall attributions.
  * Conducted systematic Fairlearn disparity audits across demographic parity and equal opportunity metrics.
  * Implemented associative, non-causal explanation translation contract disclaiming counterfactual causality.
* **Key Files Owned**:
  * `ml/src/train.py`, `ml/src/preprocess.py`, `ml/src/platform_features.py`
  * `ml/src/contract.py`, `ml/src/fairness_audit.py`
  * `docs/model-card.md`, `docs/fairness-audit.md`, `docs/model-performance.md`

---

### Member 3: Frontend Engineering & Accessibility (UI/UX) Lead
* **Name / Student ID**: `[PLACEHOLDER: Team Member 3 Name & Roll Number]`
* **Role**: Frontend Architect & Design Systems Lead
* **Primary Responsibilities**:
  * Engineered full Next.js 14 App Router single-page application with TypeScript and Tailwind CSS.
  * Built interactive Executive Dashboard with responsive KPI trend sparklines and departmental heatmaps.
  * Implemented interactive SVG TreeSHAP Waterfall Chart component (`ShapWaterfall.tsx`) with accessible tabular fallback.
  * Designed the Alert Engine management interface with interactive acknowledgment and resolution workflows.
  * Enforced WCAG 2.1 AA accessibility tokens with automated color-contrast verification across light/dark themes.
* **Key Files Owned**:
  * `inclusion-analytics/frontend/src/app/**/*`
  * `inclusion-analytics/frontend/src/components/**/*`
  * `inclusion-analytics/frontend/src/styles/globals.css`
  * `docs/ui-review-checklist.md`, `docs/accessibility.md`

---

### Member 4: Security, Reliability, DevOps & Technical Documentation Lead
* **Name / Student ID**: `[PLACEHOLDER: Team Member 4 Name & Roll Number]`
* **Role**: Senior DevOps / Security & Quality Engineer
* **Primary Responsibilities**:
  * Implemented defense-in-depth security: JWT rotation, bcrypt password hashing, PII log scrubber, and CSP middleware.
  * Authored automated load test benchmark runner (`loadtest/benchmark_runner.py`) and fault-injection chaos engine (`scripts/chaos_test.py`).
  * Automated compliance audit suites: `overclaim_scan.py`, `docs_vs_code_check.py`, and `audit_privacy.py`.
  * Designed production Dockerfiles (multi-stage non-root) and Docker Compose deployment manifests.
  * Authored comprehensive submission artifacts, DPIA, operational runbooks, and examiner viva Q&A.
* **Key Files Owned**:
  * `inclusion-analytics/backend/app/middleware/*.py`
  * `inclusion-analytics/backend/app/core/log_scrubber.py`, `metrics.py`, `sentry.py`
  * `scripts/audit/*.py`, `scripts/reset_demo.py`, `scripts/chaos_test.py`
  * `docs/compliance/*`, `docs/submission/*`, `README.md`

---

## 3. Signature & Academic Integrity Endorsement

We, the undersigned team members, affirm that the work described in this report and codebase reflects our collaborative engineering effort, that all empirical benchmarks were measured directly from the repository, and that no external sources have been utilized without proper academic attribution.

| Team Member Name | Signature | Date |
| :--- | :--- | :--- |
| `[PLACEHOLDER: Member 1 Name]` | ___________________________ | November 23, 2026 |
| `[PLACEHOLDER: Member 2 Name]` | ___________________________ | November 23, 2026 |
| `[PLACEHOLDER: Member 3 Name]` | ___________________________ | November 23, 2026 |
| `[PLACEHOLDER: Member 4 Name]` | ___________________________ | November 23, 2026 |

