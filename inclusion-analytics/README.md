# Explainable Inclusion Analytics Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![WCAG 2.1 AA](https://img.shields.io/badge/Accessibility-WCAG%202.1%20AA-success.svg)](docs/design-system.md)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%200.111-009688.svg)](backend/)
[![Next.js 14](https://img.shields.io/badge/Frontend-Next.js%2014%20App%20Router-black.svg)](frontend/)

A multi-tenant SaaS platform where higher-education and research institutions upload sensitive HR data, view automated diversity and pay-equity metrics, and receive explainable ML predictions (SHAP) with built-in privacy protection (demographic groups smaller than 5 are suppressed to prevent re-identification).

---

## 1. Architecture Overview

```
                                  BROWSER CLIENT
                 (Next.js 14 App Router, TypeScript, Tailwind CSS)
                                        │
                         httpOnly Cookies (JWTs)
                                        │
                                        ▼
                               NEXT.JS API ROUTES
                      (/api/auth/*, /api/datasets/*, /api/tenants/*)
                                        │
                     Bearer JWT (Authorization Header)
                                        │
                                        ▼
                             FASTAPI BACKEND (8000)
    ┌─────────────────────────┬─────────────────────────┬────────────────────────┐
    │     Auth & RBAC         │   Ingestion & Schema    │   Privacy Suppression  │
    │  - bcrypt / argon2      │   - Pandas (CSV/XLSX)   │   - k >= 5 Threshold   │
    │  - JWT (access/refresh) │   - Row-level Validator │   - Complementary      │
    │  - Tenant Isolation     │   - Error Reporting     │     Suppression        │
    └─────────────────────────┴─────────────────────────┴────────────────────────┘
                 │                                  │
                 ▼                                  ▼
      PostgreSQL 15 Database                 Redis 7 (Sessions & Cache)
 (tenants, users, datasets, employees)
```

### Core Architecture Pillars
- **Strict Multi-Tenancy**: Every database table carrying institution data is scoped with `tenant_id` foreign keys and indexed for strict query isolation.
- **Statistical Privacy Protection**: Any demographic subgroup aggregation with fewer than 5 individuals ($k < 5$) undergoes primary suppression and secondary complementary suppression so hidden values cannot be reverse-calculated from margin totals.
- **Zero-Token Client Leakage**: Authentication JWTs (`ia_access_token` and `ia_refresh_token`) are stored exclusively in `httpOnly`, `SameSite=Lax`, `Secure` cookies. JavaScript never accesses raw tokens.
- **Institutional UX & Design System**: WCAG 2.1 Level AA conforming interface in warm cream (`#FFF0D5`), deep blue (`#07518A`), and electric yellow (`#F5E500`), tailored to non-technical HR administrators.

---

## 2. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend API** | FastAPI 0.111 · Python 3.11/3.12 · Uvicorn · SlowAPI (Rate Limiting) |
| **Database & ORM** | PostgreSQL 15 · SQLAlchemy 2.x (Asyncio) · Alembic Migrations |
| **Cache & Sessions** | Redis 7 · Hashed Refresh Tokens in PostgreSQL |
| **Frontend UI** | Next.js 14 (App Router) · React 18 · TypeScript · Tailwind CSS |
| **State & Fetching** | TanStack Query v5 · Custom Cookie-based `apiClient` |
| **Icons & Style** | Lucide React (SVG only, no emojis as icons) · Class Variance Authority |
| **Testing** | pytest · pytest-asyncio · Jest · React Testing Library · jest-axe |

---

## 3. Quick Start & How to Run

### Option A: Complete Docker Setup (Recommended)

1. **Clone repository and configure environment variables**:
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.local.example frontend/.env.local
   ```

2. **Launch PostgreSQL, Redis, and Backend**:
   ```bash
   docker-compose up --build
   ```

3. **Run database migrations**:
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

4. **Seed demo institutional datasets**:
   ```bash
   docker-compose exec backend python scripts/seed.py
   ```

5. **Start Frontend development server**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open [http://localhost:3000](http://localhost:3000) in your browser.

---

### Option B: Local Development (Without Docker)

1. **Backend Setup**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # Or venv\Scripts\activate on Windows
   pip install -r requirements.txt
   alembic upgrade head
   python scripts/seed.py
   uvicorn app.main:app --reload --port 8000
   ```

2. **Frontend Setup**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

---

## 4. Demo Login Credentials

The seed script creates two institutional tenants with pre-configured users and realistic HR datasets:

| Tenant | Email | Password | Role | Permissions |
| :--- | :--- | :--- | :--- | :--- |
| **Demo University** (`demo.com`) | `admin@demo.com` | `DemoAdmin123!` | `admin` | Full administrative access: Ingest datasets, configure suppression parameters, view audit trail, invite teammates. |
| **Demo University** (`demo.com`) | `viewer@demo.com` | `DemoViewer123!` | `viewer` | Read-only view: Explore disparity snapshots, alerts, personal profile. Restricted from dataset uploads and tenant edits. |
| **Other Institute** (`other.edu`) | `admin@other.edu` | `OtherAdmin123!` | `admin` | Used to verify strict multi-tenant boundary isolation. |

---

## 5. UI Screenshots & Design System

The application uses an institutional data-SaaS theme with light-first warm cream and a full dark mode:

### Desktop Split-Screen Authentication
![Login Screen](docs/screenshots/login.png)
*Left: Deep Blue (`#07518A`) trust panel with value propositions and decorative yellow underline bar. Right: Warm cream (`#FFF0D5`) login card with show/hide password toggle and accessible focus ring.*

### Admin Ingestion Stepper (`/upload`)
![Upload Stepper](docs/screenshots/upload.png)
*3-step flow: 1. Prepare (column specification guide + downloadable template), 2. Upload (drag & drop zone with 10 MB limit and client-side validation), 3. Result (plain-language error report with column filters and CSV export).*

### Disparity & Privacy Suppression Monitor (`/alerts`)
![Alerts Monitor](docs/screenshots/alerts.png)
*Highlights pay gaps and promotion disparities while automatically suppressing demographic cohorts smaller than 5 ($k < 5$).*

---

## 6. Project Milestones & Phase Capabilities

### Phase 1: Institutional Foundation & Data Ingestion
- [x] Multi-tenant PostgreSQL database with indexed `tenant_id` scoping and Alembic migrations.
- [x] JWT authentication with `httpOnly` cookies, bcrypt password hashing, and RBAC matrix (Admin vs Viewer).
- [x] 3-step CSV/XLSX dataset ingestion with column-level validation and plain-language error reporting.
- [x] Statistical privacy suppression ($n < 5$) with secondary subtraction protection.
- [x] Accessible WCAG 2.1 AA UI with warm cream and deep blue palette, dark mode, keyboard navigation, and 44px touch targets.

### Phase 2: Equity & Retention Metrics Engine
- [x] Representation analytics (departmental headcounts, benchmark comparisons).
- [x] Pay equity analytics (unadjusted and within-job-level median pay gap formulas, Admin-only visibility).
- [x] Promotional velocity analytics (time-to-promotion distributions, promotion gap comparisons).
- [x] Interactive data visualizations: trend lines, heatmaps, stacked bar charts, and accessible table alternatives (`"View as table"`).

### Phase 3: Explainable Machine Learning, Algorithmic Fairness & Alert Engine
- [x] **Platform Model Training**: Production XGBoost models (`attrition_platform_v1.0.0` and `promotion_platform_v1.0.0`) trained strictly on platform-supported HR fields (`department`, `job_level`, `tenure`, `salary`, `promoted_flag`, medians).
- [x] **Protected Feature Isolation**: Demographic attributes (`gender`, `ethnicity`, `race`, `age`) are strictly prohibited from entering model training or inference pipelines.
- [x] **Mathematical TreeSHAP Explainability**: Local feature importance via `shap.TreeExplainer` with verified mathematical additivity ($\text{base} + \sum \phi_i = \text{score}$) in both log-odds and probability waterfall spaces.
- [x] **Non-Causal Plain Language Generator**: Automated sentence generator strictly enforcing correlational wording (*"is associated with"*, *"correlates with"*) and forbidding causal claims (*"because"*, *"caused by"*).
- [x] **Algorithmic Fairness Auditing**: Comprehensive Fairlearn audit reporting demographic parity difference/ratio, equal opportunity, equalized odds, and Brier calibration across gender and ethnicity. Minimum cell size ($N \ge 30$) enforced to prevent uncalibrated claims on small groups.
- [x] **7-Rule Alert Engine**: Evaluates `promotion_gap`, `pay_gap`, `representation_low`, `attrition_concentration`, `attrition_spike`, `data_quality`, and `fairness_drift` with deduplication, configurable thresholds per tenant, and acknowledgment/resolution event history.
- [x] **Small-Cell Suppression in Alerts**: Any cohort with $n < 5$ is strictly suppressed from alert generation and display.
- [x] **End-to-End Resilience**: ML client adapter with circuit breaker and graceful degradation (`state: "model_unavailable"`, HTTP 200, never a 500 error).

### Phase 4: Public Datasets & UK Gender Pay Gap Reference Benchmarking
- [x] **Public Dataset Adapter Framework**: Standardized `DatasetAdapter` interface (`describe`, `download`, `inspect`, `to_platform_schema`, `provenance`) with registry pattern (`app/adapters/`).
- [x] **Stack Overflow Annual Developer Survey (ODbL 1.0)**: Salted SHA-256 pseudonymization (`SO-` prefix), winsorization bounds, country filtering, and strict capability gating (`can_run_ml: false`, `can_calculate_promotion: false`).
- [x] **UK Government Gender Pay Gap Service (OGL v3.0)**: Statutory reference benchmarking (`scripts/load_uk_gpg.py`) ingesting 9 reporting years (2017–2025; 94,203 verified records) into a global reference table (`uk_gpg_benchmarks`).
- [x] **Privacy-by-Design Data Minimisation**: Zero company names, IDs, company numbers, or postal addresses are stored. Read-only application database access.
- [x] **Small-Cohort Privacy Floor**: Cohorts with fewer than 30 employers automatically suppress percentiles (`status: "insufficient_data"`). Suppressed tenant metrics ($k < 5$) are never estimated or synthesized.
- [x] **Formula Parity**: Statutory gap pure function `((men - women) / men) * 100.0` aligned with platform metrics and verified against UK Government Equalities Office guidance.
- [x] **Accessible Benchmarking Interface (`/benchmarks`)**: Horizontal range chart with p10–p90 band, p25–p75 interquartile box, national median tick, institution pin, `"View as table"` toggle, dynamic screen-reader aria labels, filter controls (year, sector, size band, median/mean), and drawer with full Open Government Licence v3.0 attribution.
- [x] **Comprehensive Test Suites**:
  - Playwright E2E suite (`e2e/e2e-scenarios.spec.ts`) covering Scenarios A, B, C, D.
  - Privacy and Safety Suite (`test_privacy_safety_suite.py`, 10/10 passed).
  - ML Regression Suite (`test_ml_regression.py`, 9/9 passed).
  - Frontend Jest Suite (18 test suites, 121/121 passed).
  - WCAG 2.1 AA Contrast Suite (33/33 color pairs passed).

---

## 7. Operational Performance Benchmarks (Empirical)

- **1,500 Records Batch**:
  - Inference + SHAP Waterfall Generation: `2.331 s`
  - Throughput: `643.5 records/sec`
  - Latency per employee: `1.554 ms`
- **50,000 Records Batch**:
  - Total Processing Time: `78.83 s` (`1.31 minutes`)
  - Throughput: `634.3 records/sec`
- **/ml API Latency**:
  - Uncached Explain (`/ml/explain/{employee_ref}`): `mean = 28.42 ms`, `p95 = 30.92 ms`
  - Cached Explain (Precomputed/Redis): `mean = 0.056 ms (56.44 µs)`, `p95 = 0.081 ms`
