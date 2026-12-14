# Database Schema Reference — Inclusion Analytics Platform

This document describes the complete relational database architecture for the Explainable Inclusion Analytics Platform.
The schema is managed by Alembic migrations with strict row-level multi-tenant partitioning, UUID primary keys, and comprehensive indexing.

---

## Entity Relationship Overview

```mermaid
erDiagram
    tenants ||--o{ users : "has members"
    tenants ||--o{ datasets : "owns"
    tenants ||--o{ employees : "employs"
    tenants ||--o{ alerts : "scoped to"
    tenants ||--o{ alert_thresholds : "configures"
    tenants ||--o{ audit_log : "records"
    tenants ||--o{ metrics_representation : "calculates"
    tenants ||--o{ metrics_promotion_gap : "calculates"
    tenants ||--o{ metrics_pay_gap : "calculates"
    tenants ||--o{ metrics_attrition : "calculates"
    tenants ||--o{ predictions : "scores"
    tenants ||--o{ explanations : "explains"

    users ||--o{ sessions : "authenticates"
    users ||--o{ alert_events : "acts upon"
    roles ||--o{ users : "assigns"

    datasets ||--o{ employees : "contains"
    datasets ||--o{ alerts : "triggers"
    datasets ||--o{ predictions : "evaluates"
    datasets ||--o| dataset_sources : "provenance"

    predictions ||--o{ explanations : "details"
    alerts ||--o{ alert_events : "history"
```

---

## 1. Authentication & Multi-Tenancy

### `tenants`
Institutional boundaries.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Tenant UUID (hex string) |
| `name` | VARCHAR(255) | NOT NULL | Institutional name (e.g. Demo University) |
| `domain` | VARCHAR(255) | NOT NULL, UNIQUE, INDEX | Email domain for institutional grouping |
| `settings` | JSON | DEFAULT '{}' | Custom tenant settings and feature flags |
| `created_at` | DATETIME | NOT NULL | Creation timestamp |

### `roles`
RBAC permission definitions.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Role UUID |
| `name` | VARCHAR(64) | NOT NULL, UNIQUE, INDEX | Role name (`admin`, `viewer`) |
| `permissions` | JSON | NOT NULL | Granular permission flags |

### `users`
Authenticated personnel.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | User UUID |
| `email` | VARCHAR(320) | NOT NULL, UNIQUE, INDEX | User email |
| `password_hash` | VARCHAR(255) | NOT NULL | Bcrypt hashed password |
| `role_id` | CHAR(32) | FK -> `roles.id`, INDEX | Assigned role |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT TRUE | User active flag |
| `created_at` | DATETIME | NOT NULL | Account creation timestamp |

### `sessions`
JWT refresh token rotation and revocation.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Session UUID |
| `user_id` | CHAR(32) | FK -> `users.id`, INDEX | Session owner |
| `refresh_token_hash` | VARCHAR(255) | NOT NULL | SHA-256 hash of refresh token |
| `expires_at` | DATETIME | NOT NULL | Expiration timestamp |
| `created_at` | DATETIME | NOT NULL | Session creation timestamp |
| `revoked` | BOOLEAN | NOT NULL, DEFAULT FALSE | Revocation status |

### `audit_log`
Immutable compliance audit log for sensitive operations (logins, uploads, individual inspects).
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Event UUID |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `user_id` | CHAR(32) | FK -> `users.id`, INDEX | Actor UUID |
| `action` | VARCHAR(128) | NOT NULL, INDEX | Event type (e.g. `USER_LOGIN`, `ML_EXPLANATION_VIEWED`) |
| `resource` | VARCHAR(512) | NULLABLE | Target URI or resource identifier |
| `ip_address` | VARCHAR(45) | NULLABLE | Caller IP address |
| `timestamp` | DATETIME | NOT NULL, INDEX | Event timestamp |

---

## 2. Dataset Ingestion & Personnel Data

### `datasets`
Uploaded HR demographic snapshots and public benchmark survey datasets.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Dataset UUID |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `filename` | VARCHAR(512) | NOT NULL | Original upload filename or public source name |
| `uploaded_by` | CHAR(32) | FK -> `users.id`, INDEX | Uploader UUID (or system user for public benchmarks) |
| `uploaded_at` | DATETIME | NOT NULL | Upload timestamp |
| `status` | VARCHAR(32) | NOT NULL, INDEX | Processing status (`processing`, `completed`, `failed`) |
| `row_count` | INTEGER | NULLABLE | Ingested headcount |
| `error_report` | JSON | NULLABLE | Ingestion error and validation report |
| `data_provenance` | VARCHAR(32) | NOT NULL, DEFAULT 'tenant_internal', INDEX | Provenance origin (`tenant_internal`, `public_survey`) |

### `dataset_sources`
Metadata and legal provenance tracking for public benchmarks and external datasets (e.g. Stack Overflow Annual Developer Survey).
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Provenance record UUID |
| `dataset_id` | CHAR(32) | FK -> `datasets.id`, UNIQUE, INDEX | Linked dataset snapshot |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary (e.g. dedicated 'Public Data Lab' tenant) |
| `source_name` | VARCHAR(255) | NOT NULL | Dataset name (e.g. 'Stack Overflow Annual Developer Survey') |
| `source_version` | VARCHAR(50) | NOT NULL | Edition or survey year (e.g. '2024') |
| `licence` | VARCHAR(255) | NOT NULL | Full licence identifier (e.g. 'Open Database License (ODbL) v1.0') |
| `attribution_text` | TEXT | NOT NULL | Mandatory legal attribution notice |
| `retrieved_at` | DATETIME | NOT NULL | Timestamp when the dataset was downloaded |
| `checksum_sha256` | CHAR(64) | NOT NULL | Cryptographic SHA-256 hash of original archive |
| `raw_row_count` | INTEGER | NOT NULL | Total respondents before cleaning/filtering |
| `cleaned_row_count` | INTEGER | NOT NULL | Ingested row count post-cleaning |
| `cleaning_metadata` | JSON | NOT NULL | Detailed filter and winsorization thresholds |
| `capabilities` | JSON | NOT NULL | Feature gating flags (`can_calculate_pay_gap`, `can_run_ml`, etc.) |
| `label_vocabulary` | JSON | NOT NULL | Display overrides (e.g. `{"department": "Role", "tenure": "Experience"}`) |
| `created_at` | DATETIME | NOT NULL | Record creation timestamp |

### `employees`
De-identified individual personnel records.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Row UUID |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `dataset_id` | CHAR(32) | FK -> `datasets.id`, INDEX | Dataset snapshot |
| `employee_id` | VARCHAR(128) | NOT NULL, INDEX | Institutional pseudonym ref |
| `department` | VARCHAR(255) | NOT NULL, INDEX | Departmental allocation |
| `job_level` | VARCHAR(64) | NOT NULL, INDEX | Staffing hierarchy level |
| `gender` | VARCHAR(64) | NOT NULL | Demographic gender |
| `ethnicity` | VARCHAR(128) | NOT NULL | Demographic ethnicity |
| `salary` | FLOAT | NULLABLE | Annualized compensation |
| `tenure` | FLOAT | NOT NULL | Years of service |
| `promoted_flag` | BOOLEAN | NOT NULL | Promotion in last cycle |
| `attrited_flag` | BOOLEAN | NOT NULL | Departure flag |
| `hire_date` | DATE | NULLABLE | Date of appointment |

---

## 3. Inclusion Metrics & Benchmarks

### `metrics_representation`, `metrics_promotion_gap`, `metrics_pay_gap`, `metrics_attrition`
Precomputed demographic distribution and equity metrics.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Metric UUID |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `dataset_id` | CHAR(32) | FK -> `datasets.id`, INDEX | Snapshot reference |
| `department` | VARCHAR(255) | NULLABLE | Department scope (NULL = institution-wide) |
| `job_level` | VARCHAR(64) | NULLABLE | Job level scope |
| `dimension` | VARCHAR(32) | NOT NULL | Analysis axis (`gender`, `ethnicity`) |
| `group_key` | VARCHAR(128) | NOT NULL | Group identifier (e.g. `Female`, `Asian`) |
| `group_size` | INTEGER | NOT NULL | Headcount |
| `value` | FLOAT | NULLABLE | Calculated metric value (NULL if suppressed) |
| `reference_value` | FLOAT | NULLABLE | Baseline comparison value |
| `details` | JSON | NULLABLE | Supplementary statistics |
| `computed_at` | DATETIME | NOT NULL, INDEX | Pipeline computation time |

---

## 4. Machine Learning & Explainability

### `predictions`
Batch risk predictions generated from registered platform pipelines.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Prediction UUID |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `dataset_id` | CHAR(32) | FK -> `datasets.id`, INDEX | Snapshot reference |
| `employee_ref` | VARCHAR(128) | NOT NULL, INDEX | Pseudonymous employee identifier |
| `model_name` | VARCHAR(128) | NOT NULL | Model identifier (`attrition_platform`) |
| `model_version` | VARCHAR(64) | NOT NULL | Pipeline version (e.g. `1.0.0`) |
| `score` | FLOAT | NOT NULL | Calibrated risk probability |
| `risk_band` | VARCHAR(32) | NOT NULL, INDEX | Categorical risk (`Low`, `Medium`, `High`) |
| `created_at` | DATETIME | NOT NULL | Scoring timestamp |

**Indexes**:
- `(tenant_id, dataset_id, risk_band)`
- `(tenant_id, employee_ref)`

### `explanations`
Local SHAP explanation decompositions for individual predictions.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Explanation UUID |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `prediction_id` | CHAR(32) | FK -> `predictions.id`, INDEX | Associated prediction |
| `base_value` | FLOAT | NOT NULL | SHAP expected base value |
| `top_factors` | JSON | NOT NULL | Ranked factor list with plain-language text |
| `waterfall` | JSON | NOT NULL | Waterfall cumulative step decomposition |
| `created_at` | DATETIME | NOT NULL | Timestamp |

### `model_registry`
Registered model versions and validation benchmarks.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Registry UUID |
| `name` | VARCHAR(128) | NOT NULL | Model identifier |
| `version` | VARCHAR(64) | NOT NULL, INDEX | Semantic version string |
| `metrics` | JSON | NOT NULL | PR-AUC, ROC-AUC, Brier score |
| `threshold` | JSON | NOT NULL | Risk band cut-offs |
| `is_active` | BOOLEAN | NOT NULL | Active serving flag |
| `created_at` | DATETIME | NOT NULL | Registration timestamp |

### `global_importance`
Global feature reliance vectors.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Record UUID |
| `model_version` | VARCHAR(64) | NOT NULL, INDEX | Version identifier |
| `items` | JSON | NOT NULL | Ranked mean absolute SHAP factors |
| `created_at` | DATETIME | NOT NULL | Timestamp |

---

## 5. Alerts & Disparity Notification Engine

### `alerts`
Detected threshold violations and parity risks.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Alert UUID |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `dataset_id` | CHAR(32) | FK -> `datasets.id`, INDEX | Snapshot reference |
| `type` | VARCHAR(64) | NOT NULL, INDEX | Rule type (`pay_gap`, `representation_low`, etc.) |
| `severity` | VARCHAR(16) | NOT NULL, INDEX | Severity (`info`, `watch`, `action`) |
| `title` | VARCHAR(255) | NOT NULL | Human-readable title |
| `message` | TEXT | NOT NULL | Plain-language explanation |
| `metric` | VARCHAR(64) | NOT NULL | Underlying metric key |
| `scope` | JSON | NOT NULL | Department, dimension, and group scope |
| `value` | FLOAT | NULLABLE | Observed metric value |
| `threshold` | FLOAT | NOT NULL | Trigger threshold |
| `status` | VARCHAR(32) | NOT NULL, INDEX | Workflow state (`open`, `acknowledged`, `resolved`) |
| `dedupe_key` | VARCHAR(255) | NOT NULL, INDEX | Unique hash for deduplication |
| `first_seen_at` | DATETIME | NOT NULL | Initial trigger timestamp |
| `last_seen_at` | DATETIME | NOT NULL | Most recent update |
| `created_at` | DATETIME | NOT NULL | Record creation timestamp |

### `alert_thresholds`
Customizable trigger boundaries per tenant.
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Threshold UUID |
| `tenant_id` | CHAR(32) | FK -> `tenants.id`, INDEX | Tenant boundary |
| `alert_type` | VARCHAR(64) | NOT NULL, INDEX | Target rule type |
| `threshold` | FLOAT | NOT NULL | Numeric boundary |
| `severity` | VARCHAR(16) | NOT NULL | Output severity |
| `enabled` | BOOLEAN | NOT NULL, DEFAULT TRUE | Rule active state |
| `updated_by` | VARCHAR(128) | NULLABLE | User who modified threshold |
| `updated_at` | DATETIME | NOT NULL | Last modified |

### `alert_events`
Audit history of alert triage (acknowledgements and resolutions).
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Event UUID |
| `alert_id` | CHAR(32) | FK -> `alerts.id`, INDEX | Associated alert |
| `actor_id` | CHAR(32) | FK -> `users.id`, INDEX | User performing action |
| `action` | VARCHAR(32) | NOT NULL | Action (`acknowledged`, `resolved`) |
| `note` | TEXT | NULLABLE | Remediation note |
| `created_at` | DATETIME | NOT NULL | Action timestamp |

---

## 7. Global Public Reference Data

### `uk_gpg_benchmarks`
Global UK Government Gender Pay Gap reference observations (no `tenant_id`). The application database role has read-only access to this table. Individual employer names and company numbers are never stored; only fields required for aggregate reference distributions are retained.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | CHAR(32) | PRIMARY KEY | Record UUID |
| `reporting_year` | INTEGER | NOT NULL, INDEX | Snapshot reporting year (e.g. 2017..2025) |
| `employer_size_band` | VARCHAR(64) | NOT NULL, INDEX | Employer size classification (e.g. `500 to 999`) |
| `sector` | VARCHAR(255) | NOT NULL, INDEX | Derived Standard Industrial Classification (SIC) Section |
| `sic_code` | VARCHAR(16) | NULLABLE | Primary 4-digit SIC code |
| `diff_mean_hourly_percent` | FLOAT | NULLABLE | Mean difference in hourly rate between men and women (%) |
| `diff_median_hourly_percent` | FLOAT | NULLABLE | Median difference in hourly rate between men and women (%) |
| `diff_mean_bonus_percent` | FLOAT | NULLABLE | Mean bonus pay percentage difference |
| `diff_median_bonus_percent` | FLOAT | NULLABLE | Median bonus pay percentage difference |
| `male_bonus_percent` | FLOAT | NULLABLE | Proportion of male employees receiving bonus (%) |
| `female_bonus_percent` | FLOAT | NULLABLE | Proportion of female employees receiving bonus (%) |
| `male_lower_quartile` | FLOAT | NULLABLE | Lower pay quartile male proportion (%) |
| `female_lower_quartile` | FLOAT | NULLABLE | Lower pay quartile female proportion (%) |
| `male_lower_middle_quartile` | FLOAT | NULLABLE | Lower-middle pay quartile male proportion (%) |
| `female_lower_middle_quartile` | FLOAT | NULLABLE | Lower-middle pay quartile female proportion (%) |
| `male_upper_middle_quartile` | FLOAT | NULLABLE | Upper-middle pay quartile male proportion (%) |
| `female_upper_middle_quartile` | FLOAT | NULLABLE | Upper-middle pay quartile female proportion (%) |
| `male_top_quartile` | FLOAT | NULLABLE | Top pay quartile male proportion (%) |
| `female_top_quartile` | FLOAT | NULLABLE | Top pay quartile female proportion (%) |
| `created_at` | DATETIME | NOT NULL | Ingestion timestamp |

Composite Indexes:
- `ix_uk_gpg_benchmarks_query` on `(reporting_year, sector, employer_size_band)`
- `ix_uk_gpg_benchmarks_year_measure` on `(reporting_year, diff_median_hourly_percent)`


