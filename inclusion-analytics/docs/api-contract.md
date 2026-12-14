# Inclusion Analytics Platform — Backend API Contract

> **Base URL**: `http://localhost:8000` (or configured via `NEXT_PUBLIC_API_URL`)  
> **Protocol**: HTTP/1.1 REST + JSON  
> **Authentication**: HTTP Bearer JWT tokens (`Authorization: Bearer <TOKEN>`)  
> **Error Format**: Standardized JSON envelope: `{"error": {"code": "...", "message": "...", "details": ...}, "detail": "..."}`

---

## 1. System & Health

### `GET /health`
Returns the operational health of the application, PostgreSQL, Redis, and the ML runtime service.

**Response `200 OK`**:
```json
{
  "status": "ok",
  "version": "0.1.0",
  "services": [
    {
      "service": "postgresql",
      "status": "ok",
      "detail": null
    },
    {
      "service": "redis",
      "status": "ok",
      "detail": null
    }
  ],
  "ml_model": {
    "model_name": "attrition_platform",
    "model_version": "1.0.0",
    "status": "loaded"
  }
}
```

---

## 2. Tenant Management

### `POST /tenants`
Onboards a new institution and provisions its initial administrator atomically.

**Request Body**:
```json
{
  "name": "Demo University",
  "domain": "demo.com",
  "admin_email": "admin@demo.com",
  "admin_password": "DemoAdmin123!"
}
```

**Response `201 Created`**:
```json
{
  "tenant": {
    "id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
    "name": "Demo University",
    "domain": "demo.com",
    "created_at": "2026-11-13T01:50:00Z"
  },
  "admin_user": {
    "id": "c13ea4b8-f80e-43f1-b959-1e358c279c1e",
    "email": "admin@demo.com",
    "role": "admin",
    "tenant_id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
    "is_active": true,
    "created_at": "2026-11-13T01:50:00Z"
  }
}
```

**Error `409 Conflict`**:
```json
{
  "error": {
    "code": "CONFLICT",
    "message": "A tenant with domain 'demo.com' already exists."
  },
  "detail": "A tenant with domain 'demo.com' already exists."
}
```

### `GET /tenants/me`
Retrieves the institutional profile of the currently authenticated caller's tenant.

**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK`**:
```json
{
  "id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
  "name": "Demo University",
  "domain": "demo.com",
  "created_at": "2026-11-13T01:50:00Z"
}
```

### `PUT /tenants/me`
Updates institution details (name, domain, settings) for the caller's tenant. Restricted to `admin` role. Emits a `TENANT_UPDATED` entry in the immutable audit log.

**Request Body**:
```json
{
  "name": "Demo University",
  "domain": "demo.com",
  "settings": {
    "individual_explanations_enabled": true
  }
}
```

---

## 3. Authentication & User Management

### `POST /auth/login`
Authenticates a user with email and password, returning short-lived JWT access token and rotating refresh token. Rate-limited to 5 requests per minute to prevent brute-force attacks.

**Request Body**:
```json
{
  "email": "admin@demo.com",
  "password": "DemoAdmin123!"
}
```

**Response `200 OK`**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "refresh_token": "d103a7623bea...",
  "user": {
    "id": "c2026272-3f23-491b-8414-52036e2145f4",
    "email": "admin@demo.com",
    "role": "admin",
    "tenant_id": "b1fd9fc1-b794-4469-a634-01442ce95042"
  }
}
```

### `POST /auth/refresh`
Rotates a valid refresh token and returns a new access token and rotated refresh token. Replay of an already-used refresh token invalidates the entire session family.

**Request Body**:
```json
{
  "refresh_token": "d103a7623bea..."
}
```

**Response `200 OK`**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "refresh_token": "e722781f1aec..."
}
```

### `POST /auth/logout`
Revokes the caller's active session and refresh token.

**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK`**:
```json
{
  "message": "Successfully logged out."
}
```

### `GET /auth/me`
Returns the currently authenticated user's profile, role, and tenant boundary.

**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK`**:
```json
{
  "id": "c2026272-3f23-491b-8414-52036e2145f4",
  "email": "admin@demo.com",
  "role": "admin",
  "tenant_id": "b1fd9fc1-b794-4469-a634-01442ce95042",
  "is_active": true
}
```

### `POST /auth/invite`
Invites a new colleague to the caller's tenant institution. Admin-only.

**Headers**: `Authorization: Bearer <TOKEN>`

**Request Body**:
```json
{
  "email": "colleague@demo.com",
  "role": "viewer"
}
```

**Response `201 Created`**:
```json
{
  "id": "11fc7d73-c5b3-4a00-aea4-369e1babffe6",
  "email": "colleague@demo.com",
  "role": "viewer",
  "tenant_id": "b1fd9fc1-b794-4469-a634-01442ce95042",
  "is_active": true
}
```

---

## 4. Dataset Ingestion

### `GET /datasets`
Lists all historical and active HR dataset snapshots for the caller's tenant.

**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK`**:
```json
{
  "items": [
    {
      "id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
      "filename": "demo_university_hr_data.csv",
      "uploaded_at": "2026-11-14T08:11:07Z",
      "status": "completed",
      "row_count": 1500,
      "data_provenance": "tenant_internal",
      "source_name": null
    },
    {
      "id": "8f12a45b-7c9d-4e8a-bf31-6e9d0a1b2c3d",
      "filename": "survey_results_public_2024_usa.csv",
      "uploaded_at": "2026-11-23T01:30:00Z",
      "status": "completed",
      "row_count": 12850,
      "data_provenance": "public_survey",
      "source_name": "Stack Overflow Annual Developer Survey 2024"
    }
  ],
  "total": 2
}
```

### `POST /datasets/upload`
Uploads a new CSV or XLSX personnel snapshot. Enforces schema validation, row-level error reporting, and automatic trigger of metrics recomputation and batch ML risk scoring. Restricted to Admin role.

**Headers**: `Authorization: Bearer <TOKEN>`  
**Content-Type**: `multipart/form-data`

**Response `201 Created`**:
```json
{
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "filename": "demo_university_hr_data.csv",
  "status": "processing",
  "data_provenance": "tenant_internal",
  "message": "Dataset uploaded successfully. Processing pipeline started."
}
```

### `GET /datasets/{dataset_id}`
Retrieves detailed status, row count, and any row-level schema validation errors for a specific dataset snapshot. Strictly isolated to the caller's tenant.

**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK` (Tenant Internal Snapshot)**:
```json
{
  "id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "filename": "demo_university_hr_data.csv",
  "uploaded_at": "2026-11-14T08:11:07Z",
  "status": "completed",
  "row_count": 1500,
  "data_provenance": "tenant_internal",
  "error_report": null,
  "source_metadata": null
}
```

**Response `200 OK` (Public Survey Benchmark)**:
```json
{
  "id": "8f12a45b-7c9d-4e8a-bf31-6e9d0a1b2c3d",
  "filename": "survey_results_public_2024_usa.csv",
  "uploaded_at": "2026-11-23T01:30:00Z",
  "status": "completed",
  "row_count": 12850,
  "data_provenance": "public_survey",
  "error_report": null,
  "source_metadata": {
    "source_name": "Stack Overflow Annual Developer Survey",
    "source_version": "2024",
    "licence": "Open Database License (ODbL) v1.0",
    "attribution_text": "This database is made available under the Open Database License (ODbL) v1.0. Any rights in individual contents of the database are licensed under the Database Contents License (DbCL) v1.0. Data source: Stack Exchange Inc.",
    "retrieved_at": "2026-11-23T00:00:00Z",
    "checksum_sha256": "262f04c41d99fea692e0125c342e446782233fe4",
    "raw_row_count": 65437,
    "cleaned_row_count": 12850,
    "cleaning_summary": {
      "country_filter": "United States of America",
      "currency": "USD",
      "salary_filter": "Annualized USD > 0, winsorized at 1st and 99th percentiles",
      "experience_mapping": "YearsCodePro mapped to experience bands",
      "demographic_mapping": "Multi-select demographic combinations mapped to 'Multiple / self-described'"
    },
    "capabilities": {
      "can_calculate_pay_gap": true,
      "can_calculate_representation": true,
      "can_calculate_promotion": false,
      "can_calculate_attrition": false,
      "can_run_ml": false
    },
    "label_vocabulary": {
      "department": "Role",
      "tenure": "Experience"
    }
  }
}
```

### `GET /datasets/{dataset_id}/source-profile`
Retrieves the comprehensive provenance profile, license information, capability flags, and source-specific label vocabulary for a dataset.

**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK`**:
```json
{
  "dataset_id": "8f12a45b-7c9d-4e8a-bf31-6e9d0a1b2c3d",
  "data_provenance": "public_survey",
  "source_name": "Stack Overflow Annual Developer Survey",
  "source_version": "2024",
  "licence": "Open Database License (ODbL) v1.0",
  "licence_url": "https://opendatacommons.org/licenses/odbl/1-0/",
  "attribution_text": "This database is made available under the Open Database License (ODbL) v1.0. Any rights in individual contents of the database are licensed under the Database Contents License (DbCL) v1.0. Data source: Stack Exchange Inc. (survey.stackoverflow.co)",
  "retrieved_at": "2026-11-23T00:00:00Z",
  "checksum_sha256": "262f04c41d99fea692e0125c342e446782233fe4",
  "raw_row_count": 65437,
  "cleaned_row_count": 12850,
  "cleaning_metadata": {
    "target_country": "United States of America",
    "excluded_missing_comp": 31200,
    "excluded_missing_role": 1200,
    "winsorized_lower_bound_usd": 25000.0,
    "winsorized_upper_bound_usd": 450000.0
  },
  "capabilities": {
    "can_calculate_pay_gap": true,
    "can_calculate_representation": true,
    "can_calculate_promotion": false,
    "can_calculate_attrition": false,
    "can_run_ml": false
  },
  "label_vocabulary": {
    "department": "Role",
    "tenure": "Experience"
  },
  "notes": "Cross-sectional public survey data does not track employee longitudinal velocity. Promotion and attrition metrics are explicitly disabled. ML individual risk scoring and SHAP attribution are disabled to prevent out-of-context automated decision-making on public survey benchmark subjects."
}
```


---

## 5. Metrics Endpoints

### `GET /metrics/summary`
Returns executive-level inclusion metrics, total headcount, suppressed group counts, unresolved disparity gaps count, and the primary actionable insight.

**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK`**:
```json
{
  "tenant_name": "Demo University",
  "as_of_date": "14 Nov 2026",
  "total_headcount": 1500,
  "suppressed_count": 2,
  "unresolved_gaps_count": 3,
  "top_insight": {
    "headline": "3 GAPS NEED YOUR ATTENTION.",
    "supporting_text": "Statistically significant disparities detected in Engineering compensation, Business promotion velocity, and Natural Sciences tenure progression.",
    "drill_down_href": "#gaps-review",
    "severity": "action_needed"
  },
  "metrics": {
    "representation": {
      "id": "representation",
      "title": "Under-represented groups share",
      "value": "0.91",
      "rawValue": 0.91,
      "unit": "ratio",
      "deltaLabel": "+2.1% vs last snapshot",
      "deltaDirection": "positive",
      "status": "watch",
      "statusLabel": "Watch (Not clearly different)",
      "ci_low": 0.86,
      "ci_high": 1.04,
      "significance": "unclear",
      "adjusted_significance": "unclear",
      "sparkline": [0.85, 0.87, 0.88, 0.89, 0.9, 0.91]
    },
    "promotion_gap": {
      "id": "promotion_gap",
      "title": "Promotion gap",
      "value": "-6.4",
      "rawValue": -6.4,
      "unit": "% pts",
      "deltaLabel": "+1.8 pts improvement",
      "deltaDirection": "positive",
      "status": "watch",
      "statusLabel": "Watch (Not clearly different)",
      "ci_low": -12.1,
      "ci_high": 0.8,
      "significance": "unclear",
      "adjusted_significance": "unclear",
      "sparkline": [-9.2, -8.5, -8.1, -7.4, -7.0, -6.4]
    },
    "pay_gap": {
      "id": "pay_gap",
      "title": "Pay disparity (unadjusted)",
      "value": "7.8%",
      "rawValue": 7.8,
      "unit": "%",
      "deltaLabel": "-2.4% narrowed gap",
      "deltaDirection": "positive",
      "status": "action_needed",
      "statusLabel": "Action needed",
      "ci_low": 5.2,
      "ci_high": 10.4,
      "significance": "clear",
      "adjusted_significance": "clear",
      "sparkline": [11.2, 10.5, 9.8, 9.1, 8.4, 7.8]
    },
    "attrition": {
      "id": "attrition",
      "title": "Annualized turnover rate",
      "value": "4.2%",
      "rawValue": 4.2,
      "unit": "%",
      "deltaLabel": "-0.6% turnover velocity",
      "deltaDirection": "positive",
      "status": "on_track",
      "statusLabel": "On track",
      "ci_low": 3.1,
      "ci_high": 5.4,
      "significance": "clear",
      "adjusted_significance": "clear",
      "sparkline": [5.4, 5.1, 4.8, 4.6, 4.5, 4.2]
    }
  }
}
```

### `GET /metrics/composition`
Returns workforce demographic representation across groups with primary ($k < 5$) and complementary privacy suppression.

**Headers**: `Authorization: Bearer <TOKEN>`  
**Query Parameters**:
- `dimension`: string, required (`"gender"` or `"ethnicity"`).
- `department`: string, optional (filters to department or omit for institutional total).

**Response `200 OK`**:
```json
{
  "dimension": "gender",
  "department": "Engineering",
  "total_institution_headcount": 1500,
  "total_department_headcount": 320,
  "groups": [
    {
      "group": "Female",
      "institution_count": 680,
      "institution_share": 0.453,
      "department_count": 110,
      "department_share": 0.344,
      "suppressed": false,
      "complementary_suppressed": false
    },
    {
      "group": "Male",
      "institution_count": 820,
      "institution_share": 0.547,
      "department_count": 210,
      "department_share": 0.656,
      "suppressed": false,
      "complementary_suppressed": false
    }
  ]
}
```

---

### `GET /metrics/heatmap`
Returns a 2D matrix of Department × Demographic Group disparity metrics for the latest completed dataset.

**Headers**: `Authorization: Bearer <TOKEN>`  
**Query Parameters**:
- `metric`: string, required (`"attrition"`, `"promotion-gap"`, `"representation"`, or `"pay-gap"`).
- `dimension`: string, optional (`"gender"` or `"ethnicity"`, defaults to `"gender"`).

**Response `200 OK`**:
```json
{
  "metric": "attrition",
  "dimension": "gender",
  "rows": ["Engineering", "Business", "Natural Sciences"],
  "columns": ["Female", "Male"],
  "cells": [
    {
      "row": "Engineering",
      "column": "Female",
      "value": 0.082,
      "ci_low": 0.041,
      "ci_high": 0.123,
      "significance": "clear",
      "adjusted_significance": "clear",
      "suppressed": false
    },
    {
      "row": "Engineering",
      "column": "Male",
      "value": 0.051,
      "ci_low": 0.025,
      "ci_high": 0.077,
      "significance": "clear",
      "adjusted_significance": "clear",
      "suppressed": false
    }
  ]
}
```

---

### `GET /metrics/trend`
Returns historical longitudinal metric points across completed dataset snapshots, ordered chronologically.

**Headers**: `Authorization: Bearer <TOKEN>`  
**Query Parameters**:
- `metric`: string, required (`"representation"`, `"promotion-gap"`, `"pay-gap"`, `"attrition"`).
- `dimension`: string, optional (`"gender"`, `"ethnicity"`, or `"intersectional"`).
- `department`: string, optional (specific department or institutional).

**Response `200 OK`**:
```json
{
  "metric": "representation",
  "dimension": "gender",
  "department": null,
  "points": [
    {
      "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
      "period_label": "2026-Q1",
      "computed_at": "2026-11-14T08:11:07Z",
      "value": 0.448,
      "ci_low": 0.412,
      "ci_high": 0.484,
      "significance": "clear",
      "suppressed": false
    }
  ]
}
```

#### Uncertainty and Confidence Interval Fields
All gap and disparity metric records expose:
- `ci_low`: `float | null` — Lower bound of empirical 95% bootstrap percentile confidence interval.
- `ci_high`: `float | null` — Upper bound of empirical 95% bootstrap percentile confidence interval.
- `significance`: `"clear"` | `"unclear"` | `"insufficient_data"` | `"suppressed"` | `null` — `"clear"` indicates the 95% CI excludes the null parity value ($0.0$ for gaps, $1.0$ for representation ratio).
- `adjusted_significance`: `"clear"` | `"unclear"` | `"insufficient_data"` | `"suppressed"` | `null` — Multiple-comparison Benjamini-Hochberg FDR adjusted significance across displayed cohorts.
- `status`: Updated rule — `"action_needed"` strictly requires magnitude above threshold **and** `significance == "clear"`. If the interval spans zero/parity, status is `"watch"` with `statusLabel = "Watch (Not clearly different)"`.


---

### `GET /metrics/insights`
Returns 3–5 plain-language statistical insights derived by deterministic threshold rules without LLM hallucination risk. Never exposes counts for suppressed cells ($k < 5$).

**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK`**:
```json
{
  "insights": [
    {
      "text": "Promotion velocity for underrepresented groups is 6.4 percentage points lower than the institutional average.",
      "severity": "watch",
      "link": "#promotion-gap",
      "metric": "promotion_gap"
    }
  ]
}
```

---

### `POST /metrics/recompute`
Manually recomputes all four core inclusion metrics and triggers subsequent batch ML inference for a dataset snapshot. Admin-only.

**Headers**: `Authorization: Bearer <TOKEN>`  
**Request Body**:
```json
{
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "include_intersectional": true
}
```

**Response `200 OK`**:
```json
{
  "status": "completed",
  "tenant_id": "b1fd9fc1-b794-4469-a634-01442ce95042",
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "results": {
    "representation_rows": 12,
    "pay_gap_rows": 12,
    "promotion_gap_rows": 12,
    "attrition_rows": 12,
    "total_metrics_computed": 48
  }
}
```

---

## 6. Machine Learning & Explainability Endpoints

All endpoints require JWT authentication, are strictly scoped to the authenticated caller's tenant, and write immutable entries to `audit_log`.

### Security, Fairness, & Privacy Guarantees:
- **No Protected Attributes**: Protected demographic characteristics (`gender`, `ethnicity`, age) are NEVER used as model features, never stored as explanation factors, and never surfaced in any ML API response.
- **Role-Based Access Control**:
  - `Viewer`: Authorized for aggregate/statistical endpoints (`/ml/model-info`, `/ml/importance/global`, `/ml/risk-summary`).
  - `Viewer` is forbidden (`403 Forbidden`) from individual employee endpoints (`/ml/predictions`, `/ml/explain/{employee_ref}`, `/ml/rescore`).
- **Small-Unit Privacy Suppression**:
  - In `/ml/risk-summary`, departments with fewer than 5 employees have their counts suppressed (`suppressed: true`, count values `null`), with secondary complementary suppression applied.
  - In `/ml/predictions`, employees belonging to departments with $< 5$ individuals are masked with a suppressed marker to prevent small-unit de-anonymization.
- **Tenant Isolation**:
  - Guessing another tenant's `employee_ref` returns `404 Not Found` (never revealing existence).
- **Graceful Degradation**:
  - If the ML model runtime is unavailable or failing, endpoints return `200 OK` with `state: "model_unavailable"`. The application never crashes with a `500` error due to ML availability.
- **Anti-Scraping Rate Limiting**:
  - `/ml/explain/{employee_ref}` is capped at 30 requests per minute per admin caller.
- **Non-Causal Language**:
  - Explanation templates strictly state statistical associations ("is associated with"), never causation ("because", "caused by", "leads to"). Fixed disclaimer attached to every local and global explanation.

---

### `GET /ml/model-info`
Returns platform model metadata, training provenance, cross-validation metrics, operating thresholds, and intended-use disclaimers.

**Role**: Admin, Viewer  
**Audit Action**: `ML_MODEL_INFO_VIEWED`  
**Query Parameters**:
- `model_version`: string, optional (defaults to active platform model, e.g. `"1.0.0"`).

**Response `200 OK`**:
```json
{
  "name": "Inclusion Analytics Attrition Risk Predictor",
  "version": "1.0.0",
  "state": "ready",
  "trained_date": "2026-11-14T18:19:48Z",
  "framework": "XGBoost 3.4.1 / Scikit-Learn 1.7.0",
  "metrics_summary": {
    "roc_auc": 0.812,
    "pr_auc": 0.584,
    "brier_score": 0.088,
    "f1_score": 0.562
  },
  "thresholds": {
    "low": "< 0.20",
    "medium": "0.20 - 0.45",
    "high": ">= 0.45"
  },
  "intended_use_disclaimer": "This model is designed solely for organizational decision support to identify systemic retention and equity trends. It is not intended, validated, or permitted for automated employment decisions, hiring, termination, or punitive evaluation. Protected attributes (gender, ethnicity) are strictly excluded from all model training and inference.",
  "features_used": [
    "department",
    "job_level",
    "tenure",
    "salary",
    "salary_vs_job_level_median",
    "tenure_bucket",
    "promoted_flag",
    "time_since_hire"
  ]
}
```

---

### `GET /ml/importance/global`
Returns aggregate, population-level SHAP feature importance for the active model version. Safe for general review as it reveals no individual employee records.

**Role**: Admin, Viewer  
**Audit Action**: `ML_GLOBAL_IMPORTANCE_VIEWED`  
**Caching**: Cached per `(model_version)`.  

**Response `200 OK`**:
```json
{
  "model_name": "attrition_platform",
  "model_version": "1.0.0",
  "items": [
    {
      "feature": "salary_vs_job_level_median",
      "label": "Salary vs Job-Level Median",
      "importance": 0.428,
      "direction_hint": "Lower relative compensation is associated with higher turnover risk."
    },
    {
      "feature": "tenure",
      "label": "Organizational Tenure",
      "importance": 0.264,
      "direction_hint": "Early tenure (< 1.5 yrs) and stagnant tenure without promotion correlate with elevated attrition risk."
    },
    {
      "feature": "department",
      "label": "Department Placement",
      "importance": 0.187,
      "direction_hint": "Turnover rates vary across faculties, with higher mobility in Sales and Marketing."
    },
    {
      "feature": "promoted_flag",
      "label": "Recent Promotion Status",
      "importance": 0.142,
      "direction_hint": "Lack of promotion history over extended tenure correlates with higher turnover propensity."
    },
    {
      "feature": "job_level",
      "label": "Job Level / Seniority",
      "importance": 0.098,
      "direction_hint": "Entry-level roles experience higher turnover mobility compared to senior leadership."
    }
  ],
  "disclaimer": "Feature importance represents mean absolute SHAP values across institutional validation datasets. Values indicate relative predictive reliance and do not imply direct personal causality."
}
```

---

### `GET /ml/risk-summary`
Aggregates employee turnover predictions into risk bands (`Low`, `Medium`, `High`) grouped by department for the active dataset snapshot.

**Role**: Admin, Viewer  
**Audit Action**: `ML_RISK_SUMMARY_VIEWED`  
**Query Parameters**:
- `dataset_id`: UUID string, optional (defaults to latest active dataset).
- `model_version`: string, optional (defaults to `"1.0.0"`).

**Privacy Rules**:
- Any department with fewer than 5 employees is suppressed (`suppressed: true`, counts set to `null`).
- If exactly one department is suppressed, complementary secondary suppression is applied to prevent reverse arithmetic calculation.

**Response `200 OK`**:
```json
{
  "tenant_id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
  "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a",
  "model_version": "1.0.0",
  "total_evaluated": 1500,
  "suppressed_departments_count": 1,
  "departments": [
    {
      "department": "Engineering",
      "total_headcount": 420,
      "low_risk_count": 294,
      "medium_risk_count": 88,
      "high_risk_count": 38,
      "high_risk_percentage": 9.05,
      "suppressed": false,
      "complementary_suppressed": false
    },
    {
      "department": "Sales",
      "total_headcount": 310,
      "low_risk_count": 170,
      "medium_risk_count": 92,
      "high_risk_count": 48,
      "high_risk_percentage": 15.48,
      "suppressed": false,
      "complementary_suppressed": false
    },
    {
      "department": "Human Resources",
      "total_headcount": 190,
      "low_risk_count": 142,
      "medium_risk_count": 36,
      "high_risk_count": 12,
      "high_risk_percentage": 6.32,
      "suppressed": false,
      "complementary_suppressed": false
    },
    {
      "department": "Executive Office",
      "total_headcount": null,
      "low_risk_count": null,
      "medium_risk_count": null,
      "high_risk_count": null,
      "high_risk_percentage": null,
      "suppressed": true,
      "complementary_suppressed": false
    },
    {
      "department": "Legal & Compliance",
      "total_headcount": null,
      "low_risk_count": null,
      "medium_risk_count": null,
      "high_risk_count": null,
      "high_risk_percentage": null,
      "suppressed": false,
      "complementary_suppressed": true
    }
  ]
}
```

---

### `GET /ml/predictions`
Returns a paginated, filterable list of turnover risk predictions for a dataset snapshot.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ML_PREDICTIONS_LIST_VIEWED`  
**Query Parameters**:
- `dataset_id`: UUID string, optional (defaults to latest active dataset).
- `department`: string, optional (e.g. `"Engineering"`).
- `risk_band`: string, optional (`"Low"`, `"Medium"`, or `"High"`).
- `page`: integer, optional (default: `1`, min: `1`).
- `page_size`: integer, optional (default: `20`, max: `100`).

**Privacy Safeguards**:
- Returns only pseudonymous `employee_ref` identifiers. No employee names are ever accepted or stored.
- Returns only discrete `risk_band` labels (`"Low"`, `"Medium"`, `"High"`). Raw decimal scores are restricted to individual explanation views.
- Records belonging to departments with $< 5$ employees are suppressed with `suppressed: true` to prevent de-anonymization.

**Response `200 OK`**:
```json
{
  "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a",
  "model_version": "1.0.0",
  "total": 1500,
  "page": 1,
  "page_size": 20,
  "items": [
    {
      "employee_ref": "EMP00142",
      "department": "Sales",
      "job_level": "Associate",
      "risk_band": "High",
      "suppressed": false,
      "created_at": "2026-11-14T20:00:00Z"
    },
    {
      "employee_ref": "EMP00891",
      "department": "Executive Office",
      "job_level": "Executive",
      "risk_band": null,
      "suppressed": true,
      "created_at": "2026-11-14T20:00:00Z"
    }
  ]
}
```

---

### `GET /ml/explain/{employee_ref}`
Returns an in-depth, auditable local explanation for an individual employee record, detailing base probability, SHAP waterfall breakdown, top risk factors, and plain-language associations.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ML_EXPLANATION_VIEWED` (records exact `employee_ref` and `user_id`)  
**Rate Limit**: 30 requests / minute  
**Path Parameter**:
- `employee_ref`: string, required (e.g. `"EMP00142"`).

**Privacy & Security Controls**:
- If `INDIVIDUAL_EXPLANATIONS_ENABLED=false` or disabled in tenant settings, returns `403 Forbidden`.
- If `employee_ref` belongs to another tenant or does not exist, returns `404 Not Found` (strict tenant boundary protection).
- Explanation wording uses association statements only; causal phrasing ("because", "caused by") is strictly rejected.

**Response `200 OK`**:
```json
{
  "employee_ref": "EMP00142",
  "score": 0.528,
  "risk_band": "High",
  "model_name": "attrition_platform",
  "model_version": "1.0.0",
  "base_value": 0.162,
  "top_factors": [
    {
      "feature": "salary_vs_job_level_median",
      "label": "Salary vs Level Median",
      "shap_value": 0.185,
      "direction": "increases_risk",
      "plain_text": "Compensation below the median for Associate roles is associated with higher turnover probability."
    },
    {
      "feature": "tenure",
      "label": "Tenure (1.1 yrs)",
      "shap_value": 0.092,
      "direction": "increases_risk",
      "plain_text": "Early organizational tenure (1.1 years) correlates with higher career mobility."
    },
    {
      "feature": "promoted_flag",
      "label": "Promotion Status",
      "shap_value": 0.054,
      "direction": "increases_risk",
      "plain_text": "Absence of recent promotion is associated with higher turnover propensity."
    },
    {
      "feature": "job_level",
      "label": "Job Level (Associate)",
      "shap_value": 0.035,
      "direction": "increases_risk",
      "plain_text": "Associate grade staffing bands exhibit higher historical mobility."
    }
  ],
  "waterfall": [
    { "label": "Baseline Risk", "start": 0.0, "end": 0.162, "delta": 0.162, "direction": "base" },
    { "label": "Salary vs Level Median", "start": 0.162, "end": 0.347, "delta": 0.185, "direction": "increases_risk" },
    { "label": "Early Tenure", "start": 0.347, "end": 0.439, "delta": 0.092, "direction": "increases_risk" },
    { "label": "Promotion Status", "start": 0.439, "end": 0.493, "delta": 0.054, "direction": "increases_risk" },
    { "label": "Job Level", "start": 0.493, "end": 0.528, "delta": 0.035, "direction": "increases_risk" }
  ],
  "plain_language_sentences": [
    "Compensation below the median for Associate roles is associated with higher turnover probability.",
    "Early organizational tenure (1.1 years) correlates with higher career mobility.",
    "Absence of recent promotion is associated with higher turnover propensity."
  ],
  "disclaimer": "Explanations reflect statistical associations observed in historical organizational data, not personal causality. Protected demographic characteristics (gender, ethnicity) are strictly excluded from all models. This information is intended solely for structural retention planning."
}
```

---

### `POST /ml/rescore`
Triggers an idempotent background rescore batch job for a dataset snapshot. Re-evaluates all employee records through the platform ML pipeline and stores predictions and explanations atomically.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ML_RESCORE`  

**Request Body**:
```json
{
  "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a",
  "model_version": "1.0.0"
}
```

**Response `200 OK`**:
```json
{
  "status": "completed",
  "tenant_id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
  "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a",
  "model_version": "1.0.0",
  "predictions_count": 1500,
  "explanations_count": 1500,
  "duration_ms": 312,
  "message": "Dataset rescore completed successfully. Caches invalidated."
}
```

---

## 7. Audit Logging & Compliance Endpoints

The platform maintains an immutable, append-only governance record in the `audit_log` table for all state changes, data accesses, ML views, and administrative modifications.

### Compliance Guarantees:
- **Append-Only Integrity**: DB-level triggers strictly block all `UPDATE` and `DELETE` operations on `audit_log`. There are no update or deletion endpoints.
- **Strict Role-Based Access Control**:
  - `Admin`: Full access to query and inspect audit events (`GET /audit-log`), export governance logs (`GET /audit-log/export`), and unmask IP addresses (`POST /audit-log/{id}/reveal-ip`).
  - `Viewer`: Forbidden (`403 Forbidden`) from viewing, searching, or exporting audit logs.
- **Privacy & Sanitation**: The `details` JSON field never contains raw passwords, tokens, API keys, or small-group counts ($k < 5$).
- **IP Address Masking**: By default, IP addresses are masked to `/24` (e.g. `192.168.1.***`) to protect network privacy. Revealing a full unmasked IP is restricted to Admins and generates an audit record (`AUDIT_LOG_IP_REVEALED`).
- **Correlation**: Every audit event captures `request_id`, `user_agent`, and `outcome` (`success` | `denied` | `error`).

### Action Taxonomy

| Category | Action Identifier | Trigger Condition | Sensitivity |
| :--- | :--- | :--- | :---: |
| **Authentication** | `USER_LOGIN` | Successful credential verification | Medium |
| | `USER_LOGIN_FAILED` | Invalid credentials or inactive account | High |
| | `USER_LOGOUT` | Session revocation / refresh token invalidation | Low |
| | `USER_INVITE` | Administrator invites a new colleague | Medium |
| **Dataset Ingestion** | `DATASET_UPLOAD` | HR personnel snapshot uploaded | High |
| | `DATASET_LIST` | Listing dataset snapshots | Low |
| | `DATASET_VIEW` | Viewing dataset details or error reports | Low |
| **Metrics Pipeline** | `METRICS_SUMMARY` | Executive inclusion summary viewed | Low |
| | `METRICS_TREND` | Longitudinal trend metrics inspected | Low |
| | `METRICS_HEATMAP` | 2D disparity matrix viewed | Low |
| | `METRICS_COMPOSITION` | Demographic composition inspected | Low |
| | `METRICS_INSIGHTS` | Deterministic insights queried | Low |
| | `METRICS_RECOMPUTE` | Manual metrics & ML recompute triggered | High |
| **ML & Explainability** | `ML_MODEL_INFO_VIEWED` | Platform model metadata viewed | Low |
| | `ML_GLOBAL_IMPORTANCE_VIEWED` | Population SHAP summary viewed | Low |
| | `ML_RISK_SUMMARY_VIEWED` | Departmental risk breakdown viewed | Medium |
| | `ML_PREDICTIONS_LIST_VIEWED` | Paginated employee risk list accessed | High |
| | `ML_EXPLANATION_VIEWED` | Individual local SHAP attribution opened | Critical |
| | `ML_RESCORE` | Batch model re-scoring executed | High |
| **Alert Engine** | `ALERT_LIST_VIEWED` | Institutional alerts list viewed | Low |
| | `ALERT_DETAIL_VIEWED` | Single alert inspected | Low |
| | `ALERT_ACKNOWLEDGED` | Alert acknowledged with note | Medium |
| | `ALERT_RESOLVED` | Alert resolved by administrator | Medium |
| | `ALERT_THRESHOLDS_VIEWED` | Alert configuration inspected | Low |
| | `ALERT_THRESHOLDS_UPDATED` | Disparity thresholds modified | High |
| | `ALERT_EVALUATED` | Automated rule evaluation pass | Medium |
| **Tenant Settings** | `TENANT_VIEWED` | Institutional profile viewed | Low |
| | `TENANT_UPDATED` | Institutional metadata updated | High |
| **Governance & Exports**| `AUDIT_LOG_VIEWED` | Audit log stream queried | High |
| | `AUDIT_LOG_EXPORTED` | Audit log CSV exported | Critical |
| | `AUDIT_LOG_IP_REVEALED` | Unmasked IP address inspected | High |
| | `EXPORT_METRICS` | Aggregated metrics exported to CSV | High |
| | `EXPORT_ALERTS` | Alerts list exported to CSV | High |

---

### `GET /audit-log`
Retrieves a paginated, filtered, and searchable stream of audit log entries for the caller's tenant.

**Role**: Admin only (`403 Forbidden` for Viewer)  
**Audit Action**: `AUDIT_LOG_VIEWED`  
**Query Parameters**:
- `user`: string, optional (user ID UUID or email substring).
- `action`: string, optional (specific action identifier, e.g. `"USER_LOGIN"`).
- `resource`: string, optional (resource filter).
- `outcome`: string, optional (`"success"`, `"denied"`, or `"error"`).
- `start_date`: ISO datetime string, optional.
- `end_date`: ISO datetime string, optional.
- `search`: string, optional (case-insensitive search across action and resource).
- `sort_by`: string, optional (defaults to `"timestamp"`).
- `sort_order`: string, optional (`"asc"` or `"desc"`, defaults to `"desc"`).
- `page`: integer, optional (defaults to `1`).
- `page_size`: integer, optional (defaults to `20`, maximum `100`).

**Response `200 OK`**:
```json
{
  "items": [
    {
      "id": "e4b2d1c0-7819-4fa2-bf41-47120db82419",
      "tenant_id": "b1fd9fc1-b794-4469-a634-01442ce95042",
      "user_id": "11fc7d73-c5b3-4a00-aea4-369e1babffe6",
      "user_email": "admin@demo.com",
      "action": "USER_LOGIN",
      "resource": "auth/login",
      "timestamp": "2026-11-16T18:30:00Z",
      "ip_address": "192.168.1.***",
      "ip_masked": true,
      "request_id": "req_8a7d2b1f",
      "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
      "outcome": "success",
      "details": {
        "auth_method": "password",
        "role": "admin"
      }
    }
  ],
  "total": 48,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

---

### `POST /audit-log/{id}/reveal-ip`
Unmasks the full original IP address for a specific audit log record. Admin-only. This action is itself immutably audit-logged.

**Role**: Admin only (`403 Forbidden` for Viewer)  
**Audit Action**: `AUDIT_LOG_IP_REVEALED`  
**Headers**: `Authorization: Bearer <TOKEN>`

**Response `200 OK`**:
```json
{
  "id": "e4b2d1c0-7819-4fa2-bf41-47120db82419",
  "ip_address": "192.168.1.104",
  "revealed_by": "11fc7d73-c5b3-4a00-aea4-369e1babffe6",
  "revealed_at": "2026-11-16T18:35:10Z"
}
```

---

### `GET /audit-log/export`
Streams the caller tenant's audit log events as a CSV file with neutralized formula injection and standardized comment metadata header.

**Role**: Admin only (`403 Forbidden` for Viewer)  
**Audit Action**: `AUDIT_LOG_EXPORTED`  
**Rate Limit**: 10 requests per minute per tenant  
**Query Parameters**: Same filters as `GET /audit-log`.

**Response `200 OK`**:
- **Content-Type**: `text/csv; charset=utf-8`
- **Content-Disposition**: `attachment; filename="audit_log_demo_university_20261116.csv"`

---

---

## 8. Alert Engine Endpoints

The Alert Engine evaluates equity, retention risk, fairness drift, and data quality rules against dataset snapshots.
All endpoints are tenant-isolated, enforce strict RBAC, and log immutable audit entries.

### `GET /alerts`
Retrieves a paginated list of alerts for the caller's tenant with filtering and sorting options.

**Role**: Admin, Viewer (Pay gap alerts are masked if the user lacks pay analytics permission)  
**Audit Action**: `ALERTS_LIST_VIEWED`  

**Query Parameters**:
- `status` (optional): Filter by `open`, `acknowledged`, `resolved`. Default: `open`.
- `severity` (optional): Filter by `action`, `watch`, `info`.
- `type` (optional): Filter by alert type (`promotion_gap`, `pay_gap`, `representation_low`, `attrition_concentration`, `attrition_spike`, `fairness_drift`, `data_quality`).
- `department` (optional): Filter by department name.
- `page` (optional): Page number (default: `1`).
- `page_size` (optional): Items per page (default: `20`, max: `100`).
- `sort_by` (optional): Field to sort by (`severity`, `created_at`, `last_seen_at`, `value`). Default: `created_at`.
- `sort_order` (optional): `asc` or `desc`. Default: `desc`.

**Response `200 OK`**:
```json
{
  "total": 3,
  "page": 1,
  "page_size": 20,
  "total_pages": 1,
  "items": [
    {
      "id": "c8a14b30-3112-4f11-9a99-b1d42890ac01",
      "tenant_id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
      "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a",
      "type": "promotion_gap",
      "severity": "action",
      "title": "Promotion velocity gap exceeds 15pp in Engineering",
      "message": "Disparity of 19.0 percentage points detected for Female staff compared to reference group in Engineering.",
      "metric": "promotion_gap",
      "scope": {
        "department": "Engineering",
        "dimension": "gender",
        "group_key": "Female"
      },
      "value": 19.05,
      "threshold": 15.0,
      "status": "open",
      "dedupe_key": "promotion_gap:Engineering:gender:Female",
      "first_seen_at": "2026-11-15T08:00:00Z",
      "last_seen_at": "2026-11-15T12:00:00Z",
      "created_at": "2026-11-15T08:00:00Z",
      "drill_down_href": "/dashboard/promotion-gap?department=Engineering&dimension=gender"
    }
  ]
}
```

---

### `GET /alerts/{id}`
Retrieves detailed information for an alert including plain-language rule explanation, threshold rationale, deep link to metric drill-down, and complete event history (acknowledgments, resolutions).

**Role**: Admin, Viewer (Pay gap alerts return `403 Forbidden` if unauthorized)  
**Audit Action**: `ALERT_DETAIL_VIEWED`  

**Response `200 OK`**:
```json
{
  "id": "c8a14b30-3112-4f11-9a99-b1d42890ac01",
  "tenant_id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
  "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a",
  "type": "promotion_gap",
  "severity": "action",
  "title": "Promotion velocity gap exceeds 15pp in Engineering",
  "message": "Disparity of 19.0 percentage points detected for Female staff compared to reference group in Engineering.",
  "metric": "promotion_gap",
  "scope": {
    "department": "Engineering",
    "dimension": "gender",
    "group_key": "Female"
  },
  "value": 19.05,
  "threshold": 15.0,
  "status": "open",
  "dedupe_key": "promotion_gap:Engineering:gender:Female",
  "first_seen_at": "2026-11-15T08:00:00Z",
  "last_seen_at": "2026-11-15T12:00:00Z",
  "created_at": "2026-11-15T08:00:00Z",
  "drill_down_href": "/dashboard/promotion-gap?department=Engineering&dimension=gender",
  "rule_explanation": "Fires when the promotion rate difference between a focal cohort and the reference group in a department exceeds the configured institutional disparity threshold (15.0 percentage points).",
  "events": [
    {
      "id": "d1a14b30-3112-4f11-9a99-b1d42890ac02",
      "alert_id": "c8a14b30-3112-4f11-9a99-b1d42890ac01",
      "actor_id": "c13ea4b8-f80e-43f1-b959-1e358c279c1e",
      "actor_email": "admin@demo.com",
      "action": "created",
      "note": "Alert automatically generated by Alert Engine runner.",
      "created_at": "2026-11-15T08:00:00Z"
    }
  ]
}
```

---

### `POST /alerts/{id}/acknowledge`
Acknowledges an active alert, indicating that HR leadership is actively reviewing the finding.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ALERT_ACKNOWLEDGED`  

**Request Body**:
```json
{
  "note": "Reviewed by Inclusion Committee. Scheduling meeting with department dean."
}
```

**Response `200 OK`**:
```json
{
  "status": "acknowledged",
  "alert_id": "c8a14b30-3112-4f11-9a99-b1d42890ac01",
  "updated_at": "2026-11-15T14:30:00Z"
}
```

---

### `POST /alerts/{id}/resolve`
Marks an alert as resolved with an optional closing rationale.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ALERT_RESOLVED`  

**Request Body**:
```json
{
  "note": "Intervention completed: promotional review guidelines aligned."
}
```

**Response `200 OK`**:
```json
{
  "status": "resolved",
  "alert_id": "c8a14b30-3112-4f11-9a99-b1d42890ac01",
  "updated_at": "2026-11-15T15:00:00Z"
}
```

---

### `GET /alerts/summary`
Returns counts of alerts grouped by severity and status. Used to render in-app notification badges and summary widgets.

**Role**: Admin, Viewer (Pay gap alerts excluded for unauthorized viewers)  
**Audit Action**: `ALERTS_SUMMARY_VIEWED`  

**Response `200 OK`**:
```json
{
  "total_open": 5,
  "by_severity": {
    "action": 2,
    "watch": 2,
    "info": 1
  },
  "by_status": {
    "open": 5,
    "acknowledged": 1,
    "resolved": 4
  },
  "suppressed_groups_note": "Some alerts were suppressed to protect individual privacy (< 5 individuals per cell)."
}
```

---

### `GET /alerts/thresholds`
Returns the configurable rule thresholds and severity mappings for the caller's tenant.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ALERT_THRESHOLDS_VIEWED`  

**Response `200 OK`**:
```json
{
  "tenant_id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
  "thresholds": [
    {
      "id": "e1a14b30-3112-4f11-9a99-b1d42890ac11",
      "alert_type": "promotion_gap",
      "threshold": 10.0,
      "severity": "action",
      "enabled": true,
      "updated_by": "admin@demo.com",
      "updated_at": "2026-11-15T08:00:00Z"
    },
    {
      "id": "e1a14b30-3112-4f11-9a99-b1d42890ac12",
      "alert_type": "pay_gap",
      "threshold": 5.0,
      "severity": "action",
      "enabled": true,
      "updated_by": "admin@demo.com",
      "updated_at": "2026-11-15T08:00:00Z"
    },
    {
      "id": "e1a14b30-3112-4f11-9a99-b1d42890ac13",
      "alert_type": "representation_low",
      "threshold": 0.20,
      "severity": "watch",
      "enabled": true,
      "updated_by": "admin@demo.com",
      "updated_at": "2026-11-15T08:00:00Z"
    },
    {
      "id": "e1a14b30-3112-4f11-9a99-b1d42890ac14",
      "alert_type": "attrition_concentration",
      "threshold": 0.35,
      "severity": "action",
      "enabled": true,
      "updated_by": "admin@demo.com",
      "updated_at": "2026-11-15T08:00:00Z"
    },
    {
      "id": "e1a14b30-3112-4f11-9a99-b1d42890ac15",
      "alert_type": "attrition_spike",
      "threshold": 5.0,
      "severity": "action",
      "enabled": true,
      "updated_by": "admin@demo.com",
      "updated_at": "2026-11-15T08:00:00Z"
    },
    {
      "id": "e1a14b30-3112-4f11-9a99-b1d42890ac16",
      "alert_type": "fairness_drift",
      "threshold": 0.80,
      "severity": "watch",
      "enabled": true,
      "updated_by": "admin@demo.com",
      "updated_at": "2026-11-15T08:00:00Z"
    },
    {
      "id": "e1a14b30-3112-4f11-9a99-b1d42890ac17",
      "alert_type": "data_quality",
      "threshold": 0.05,
      "severity": "watch",
      "enabled": true,
      "updated_by": "admin@demo.com",
      "updated_at": "2026-11-15T08:00:00Z"
    }
  ]
}
```

---

### `PUT /alerts/thresholds`
Updates threshold levels, severities, or enabled toggles for one or more alert types. Validates numerical ranges and writes an audit log with previous vs. new values.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ALERT_THRESHOLDS_UPDATED`  

**Request Body**:
```json
{
  "thresholds": [
    {
      "alert_type": "promotion_gap",
      "threshold": 12.5,
      "severity": "action",
      "enabled": true
    },
    {
      "alert_type": "fairness_drift",
      "threshold": 0.82,
      "severity": "action",
      "enabled": true
    }
  ]
}
```

**Response `200 OK`**:
```json
{
  "status": "updated",
  "updated_count": 2,
  "thresholds": [ ... ]
}
```

---

### `POST /alerts/run`
Manually triggers alert engine evaluation on the latest or specified dataset. Runs idempotently, updates dedupe keys, auto-resolves healed conditions, and escalates worsened values.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ALERTS_EVALUATION_RUN`  

**Request Body** (optional):
```json
{
  "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a"
}
```

**Response `200 OK`**:
```json
{
  "status": "completed",
  "tenant_id": "7fa12bf2-41f2-4e5b-b9d9-f5383500201d",
  "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a",
  "alerts_created": 3,
  "alerts_updated": 0,
  "alerts_resolved": 0,
  "suppressed_groups_count": 1,
  "duration_ms": 42
}
```

---

### `GET /alerts/preview`
Performs an in-memory, read-only dry run evaluation against the tenant's current active dataset snapshot. Enables live calculation of "Would currently trigger N alerts" when administrators modify threshold values or toggles in settings without persisting changes to the database.

**Role**: ADMIN ONLY (`Viewer` receives `403 Forbidden`)  
**Audit Action**: `ALERT_PREVIEW_CALCULATED`  

**Query Parameters** (optional):
- `alert_type`: Target rule type to evaluate (e.g. `promotion_gap`, `pay_gap`, `representation_low`, `attrition_concentration`, `attrition_spike`, `fairness_drift`, `data_quality`).
- `threshold`: Hypothetical numerical threshold value to test.
- `severity`: Hypothetical severity level (`action`, `watch`, `info`).
- `enabled`: Hypothetical enabled state (`true` or `false`).
- `dataset_id`: Optional specific dataset snapshot UUID.

**Response `200 OK`**:
```json
{
  "dataset_id": "e2a1b94c-5301-49cf-9391-72993a401b5a",
  "total_would_trigger": 2,
  "suppressed_count": 1,
  "counts_by_type": {
    "promotion_gap": 2,
    "pay_gap": 0
  },
  "preview_items": [
    {
      "type": "promotion_gap",
      "severity": "action",
      "title": "Promotion velocity gap exceeds 12.0pp in Engineering",
      "message": "Disparity of 19.0 percentage points detected for Female staff compared to reference group in Engineering.",
      "metric": "promotion_gap",
      "scope": {
        "department": "Engineering",
        "dimension": "gender",
        "group_key": "Female"
      },
      "value": 19.05,
      "threshold": 12.0,
      "drill_down_href": "/dashboard/promotion-gap?department=Engineering&dimension=gender"
    }
  ]
}
```

---

## 9. Safe Export Endpoints

The Export API provides streaming, tamper-resistant CSV downloads for governance, compliance reporting, and executive reviews.

### Safety & Privacy Guarantees:
- **Role-Based Access Control**: Restricted to `Admin` role only. `Viewer` requests receive `403 Forbidden`.
- **Shared Privacy Suppression (R1)**: Metric rows apply the exact same primary ($k < 5$) and complementary suppression rules as the API and UI. Any cell derived from fewer than 5 people has its metric replaced with `[SUPPRESSED]` and its headcount obscured/omitted.
- **CSV Formula Injection Neutralization**: Any cell whose value begins with `= `, `+`, `-`, `@`, `\t`, or `\r` is automatically prefixed with a single quote character (`'`) to neutralize dynamic formula execution when opened in Microsoft Excel, LibreOffice, or Google Sheets.
- **Standardized Governance Metadata Header**: Exports prepend an immutable metadata comment block (`#` lines) containing:
  - Generation timestamp (UTC ISO-8601)
  - Institution / Tenant name and ID
  - Applied query filters
  - Data version / dataset snapshot reference
  - Privacy disclosure note: `"Notice: Groups with fewer than 5 people are suppressed to protect privacy."`
  - Required ethical decision-support disclaimer: `"A decision-support tool, not a decision. Explanations reflect statistical associations observed in historical organizational data, not personal causality. Protected demographic characteristics (gender, ethnicity) are strictly excluded from all models. This information supports human judgment and never makes automated employment decisions."`
- **Streaming & Memory Safety**: Responses are streamed via chunked transfer encoding (`StreamingResponse(media_type="text/csv")`) with a hard cap of 10,000 rows to prevent Denial-of-Service and memory exhaustion.
- **Rate Limiting**: Capped at 10 export requests per minute per tenant.
- **Audit Logging**: Every export event is immutably recorded in `audit_log` (`EXPORT_METRICS` or `EXPORT_ALERTS`).
- **Strict Prohibition on Individual Records**: Individual employee-level predictions, risk scores, and SHAP local attributions CANNOT be exported in CSV, Excel, or any other bulk format. Any request targeting employee-level export is permanently rejected with `404 Not Found`.

---

### `GET /export/metrics.csv`
Streams aggregated institutional and departmental inclusion metrics as a safe CSV file.

**Role**: Admin only (`403 Forbidden` for Viewer)  
**Audit Action**: `EXPORT_METRICS`  
**Rate Limit**: 10 requests / minute per tenant  
**Query Parameters**:
- `dataset_id`: UUID string, optional (defaults to latest active dataset).
- `dimension`: string, optional (`"gender"`, `"ethnicity"`, or `"all"`, defaults to `"all"`).
- `department`: string, optional (filters to specific department, or institutional total if omitted).

**Response `200 OK`**:
- **Content-Type**: `text/csv; charset=utf-8`
- **Content-Disposition**: `attachment; filename="metrics_export_demo_university_20261116.csv"`

**Example CSV Output**:
```csv
# Inclusion Analytics Platform - Institutional Metrics Export
# Generated: 2026-11-16T18:40:00Z
# Institution: Demo University (b1fd9fc1-b794-4469-a634-01442ce95042)
# Dataset ID: cb25c63e-4a2c-47f8-bb90-77e68d16bf93
# Filters: dimension=gender, department=Engineering
# Privacy Notice: Groups with fewer than 5 people are suppressed to protect individual confidentiality.
# Disclaimer: A decision-support tool, not a decision. Explanations reflect statistical associations observed in historical organizational data, not personal causality. Protected demographic characteristics (gender, ethnicity) are strictly excluded from all models. This information supports human judgment and never makes automated employment decisions.
Department,Dimension,Group,Headcount,Representation_Share,Promotion_Rate,Pay_Disparity_Pct,Attrition_Rate,Suppressed
Engineering,gender,Female,110,0.344,0.064,-1.8%,0.082,false
Engineering,gender,Male,210,0.656,0.128,ref,0.051,false
Engineering,gender,Non-Binary,[SUPPRESSED],[SUPPRESSED],[SUPPRESSED],[SUPPRESSED],[SUPPRESSED],true
```

---

### `GET /export/alerts.csv`
Streams the caller tenant's equity and retention alerts as a safe CSV file.

**Role**: Admin only (`403 Forbidden` for Viewer)  
**Audit Action**: `EXPORT_ALERTS`  
**Rate Limit**: 10 requests / minute per tenant  
**Query Parameters**:
- `dataset_id`: UUID string, optional.
- `status`: string, optional (`"open"`, `"acknowledged"`, `"resolved"`).
- `severity`: string, optional (`"action"`, `"watch"`, `"info"`).
- `type`: string, optional (rule type).

**Response `200 OK`**:
- **Content-Type**: `text/csv; charset=utf-8`
- **Content-Disposition**: `attachment; filename="alerts_export_demo_university_20261116.csv"`

**Example CSV Output**:
```csv
# Inclusion Analytics Platform - Alerts Export
# Generated: 2026-11-16T18:40:00Z
# Institution: Demo University (b1fd9fc1-b794-4469-a634-01442ce95042)
# Privacy Notice: Groups with fewer than 5 people are suppressed to protect individual confidentiality.
# Disclaimer: A decision-support tool, not a decision. Explanations reflect statistical associations observed in historical organizational data, not personal causality. Protected demographic characteristics (gender, ethnicity) are strictly excluded from all models. This information supports human judgment and never makes automated employment decisions.
Alert_ID,Severity,Status,Type,Title,Department,Dimension,Group,Value,Threshold,First_Seen,Last_Seen
8b1d4f2a-...,action,open,promotion_gap,'Promotion velocity gap exceeds 12.0pp,Engineering,gender,Female,19.05,12.00,2026-11-14T08:15:00Z,2026-11-16T18:00:00Z
```

---

## 10. Privacy, Consent & Data Control Endpoints

### `GET /privacy/consent`
Inspects whether the current authenticated user has accepted the active version of the pre-upload consent notice.

**Role**: Admin & Viewer  
**Response `200 OK`**:
```json
{
  "has_consented": true,
  "active_version": "1.0.0",
  "accepted_version": "1.0.0",
  "accepted_at": "2026-11-17T09:30:00Z",
  "text_hash": "a8f3b2c1..."
}
```

---

### `POST /privacy/consent`
Records explicit acceptance of the pre-upload data authority and de-identification consent notice.

**Role**: Admin only  
**Audit Action**: `CONSENT_ACCEPTED`  
**Request Body**:
```json
{
  "version": "1.0.0",
  "authority_confirmed": true,
  "deidentification_confirmed": true
}
```
*Note: Both checkboxes must be `true`. Rejects with `422 Unprocessable Entity` if either is `false`.*

**Response `200 OK`**:
```json
{
  "status": "recorded",
  "version": "1.0.0",
  "accepted_at": "2026-11-17T09:30:00Z"
}
```

---

### `GET /privacy/settings`
Returns tenant-level privacy, retention, and explainability controls.

**Role**: Admin only (`403 Forbidden` for Viewer)  
**Response `200 OK`**:
```json
{
  "tenant_id": "b1fd9fc1-b794-4469-a634-01442ce95042",
  "suppression_threshold": 5,
  "individual_explanations_enabled": true,
  "data_retention_months": 12,
  "keep_aggregates_after_purge": false,
  "data_provenance": "demo",
  "deletion_status": "active",
  "deletion_requested_at": null,
  "deletion_scheduled_at": null
}
```

---

### `PUT /privacy/settings`
Updates tenant-level privacy and retention configurations.

**Role**: Admin only  
**Audit Action**: `PRIVACY_SETTINGS_UPDATED`  
**Request Body**:
```json
{
  "individual_explanations_enabled": true,
  "data_retention_months": 24,
  "keep_aggregates_after_purge": true
}
```
*Note: `suppression_threshold` is immutable via API (must be changed via backend environment and can never be < 5).*

**Response `200 OK`**:
```json
{
  "status": "updated",
  "settings": {
    "suppression_threshold": 5,
    "individual_explanations_enabled": true,
    "data_retention_months": 24,
    "keep_aggregates_after_purge": true
  }
}
```

---

### `GET /privacy/consents/history`
Returns an immutable historical audit list of all consent acceptances recorded for this tenant.

**Role**: Admin only  
**Response `200 OK`**:
```json
{
  "items": [
    {
      "id": "e4b2d1c0-...",
      "user_email": "admin@demo.com",
      "version": "1.0.0",
      "text_hash": "a8f3b2c1...",
      "accepted_at": "2026-11-17T09:30:00Z",
      "ip_address": "192.168.1.***"
    }
  ]
}
```

---

### `POST /privacy/export`
Generates an institutional data export bundle as a downloadable ZIP archive containing dataset metadata, aggregated metrics, alerts history, and an audit summary.

**Role**: Admin only  
**Audit Action**: `PRIVACY_BUNDLE_EXPORTED`  
**Rate Limit**: 5 requests / hour per tenant  
**Response `200 OK`**:
- **Content-Type**: `application/zip`
- **Content-Disposition**: `attachment; filename="institution_data_bundle_demo_university_20261117.zip"`
*Guarantees: Strict $k < 5$ suppression applied to all contained metrics; formula cells neutralized; zero individual-level predictions or SHAP explanations included.*

---

### `DELETE /privacy/datasets/{dataset_id}`
Permanently removes a single uploaded dataset and its associated employees, raw predictions, explanations, and derived alerts, triggering metric recomputation.

**Role**: Admin only  
**Audit Action**: `DATASET_PURGED`  
**Response `200 OK`**:
```json
{
  "status": "deleted",
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "records_removed": 1500,
  "message": "Dataset and derived records successfully removed"
}
```

---

### `DELETE /privacy/employees/{employee_ref}`
Permanently erases an individual employee's record, predictions, and explanations, recomputing affected department metrics.

**Role**: Admin only  
**Audit Action**: `EMPLOYEE_ERASED`  
*Privacy Note: Audit log details contain only a hashed reference and timestamp, never raw employee demographic or salary data.*

**Response `200 OK`**:
```json
{
  "status": "erased",
  "employee_ref": "EMP_0042",
  "message": "Employee record, predictions, and explanations permanently erased"
}
```

---

### `POST /privacy/institution/request-deletion`
Initiates a 7-day cooling-off deletion period for the entire institution. Requires explicit typed confirmation of the institution name.

**Role**: Admin only  
**Audit Action**: `INSTITUTION_DELETION_REQUESTED`  
**Request Body**:
```json
{
  "confirm_institution_name": "Demo University"
}
```

**Response `200 OK`**:
```json
{
  "status": "pending_deletion",
  "deletion_requested_at": "2026-11-17T12:00:00Z",
  "deletion_scheduled_at": "2026-11-24T12:00:00Z",
  "cooling_off_days_remaining": 7,
  "message": "Institution marked for deletion. A 7-day cooling-off window is active."
}
```

---

### `POST /privacy/institution/cancel-deletion`
Cancels a pending institution deletion during the 7-day cooling-off period, restoring active status.

**Role**: Admin only  
**Audit Action**: `INSTITUTION_DELETION_CANCELLED`  
**Response `200 OK`**:
```json
{
  "status": "active",
  "message": "Institution deletion request cancelled. Institutional access restored."
}
```

---

### `POST /privacy/retention/purge`
Initiates an idempotent retention purge job deleting raw employee records, predictions, and explanations older than the tenant's `data_retention_months` setting.

**Role**: Admin only  
**Audit Action**: `RETENTION_PURGE_EXECUTED`  
**Query Parameters**:
- `dry_run`: boolean (default `false`)

**Response `200 OK`**:
```json
{
  "dry_run": false,
  "retention_months": 12,
  "cutoff_date": "2025-11-17T12:00:00Z",
  "datasets_purged": 2,
  "employees_purged": 3400,
  "predictions_purged": 3400,
  "aggregates_retained": false
}
```

---

## 11. Public Benchmarks (UK Gender Pay Gap Reference)

All benchmark endpoints read from the global `uk_gpg_benchmarks` public reference table (no `tenant_id`). The application database role has read-only access to this table. Individual employer names are never stored or returned.

### `GET /benchmarks/gender-pay-gap`
Returns aggregate distribution percentiles for UK reporting employers matching the selected criteria. If fewer than 30 employers match, the distribution is suppressed to prevent statistical skew and identification.

**Role**: Admin, Viewer  
**Audit Action**: `BENCHMARK_DISTRIBUTION_VIEWED`  
**Cache**: In-memory Redis / local cache TTL 3600s; cache keys include query parameters.  
**Query Parameters**:
- `year`: integer (e.g. `2023`, `2024`; default: latest complete year)
- `sector`: string (optional, Standard Industrial Classification section or 2-digit division)
- `size_band`: string (optional, e.g. `"250 to 499"`, `"500 to 999"`, `"1000 to 4999"`, `"5000 or more"`, `"Less than 250"`)
- `measure`: string (`"median"` or `"mean"`, default: `"median"`)

**Response `200 OK` (Sufficient Data, >= 30 Employers)**:
```json
{
  "status": "ok",
  "year": 2023,
  "measure": "median",
  "sector": "M - Professional, scientific and technical activities",
  "size_band": "500 to 999",
  "n_employers": 482,
  "percentiles": {
    "p10": 1.2,
    "p25": 6.8,
    "p50": 13.5,
    "p75": 21.4,
    "p90": 30.1
  },
  "quartiles_avg": {
    "lower_female": 54.2,
    "lower_middle_female": 46.1,
    "upper_middle_female": 39.8,
    "top_female": 31.4
  },
  "source": {
    "name": "UK Government Gender Pay Gap Service",
    "licence": "Open Government Licence v3.0 (OGL v3.0)",
    "attribution": "Contains public sector information licensed under the Open Government Licence v3.0.",
    "url": "https://gender-pay-gap.service.gov.uk"
  }
}
```

**Response `200 OK` (Insufficient Data, < 30 Employers)**:
```json
{
  "status": "insufficient_data",
  "year": 2023,
  "measure": "median",
  "sector": "Mining and quarrying",
  "size_band": "5000 or more",
  "n_employers": 14,
  "percentiles": null,
  "quartiles_avg": null,
  "message": "Fewer than 30 reporting employers meet the selected criteria. Aggregate distribution suppressed to prevent statistical skew.",
  "source": {
    "name": "UK Government Gender Pay Gap Service",
    "licence": "Open Government Licence v3.0 (OGL v3.0)",
    "attribution": "Contains public sector information licensed under the Open Government Licence v3.0.",
    "url": "https://gender-pay-gap.service.gov.uk"
  }
}
```

---

### `GET /benchmarks/compare`
Compares the calling tenant's own pay gap metric against the UK reference distribution. Returns categorical percentile bands rather than false-precision ranks. Suppressed or unavailable tenant metrics are never estimated.

**Role**: Admin, Viewer (subject to pay gap role permissions)  
**Audit Action**: `BENCHMARK_COMPARE_VIEWED`  
**Query Parameters**:
- `dataset_id`: UUID (optional; defaults to caller's latest active dataset)
- `year`: integer (optional; defaults to benchmark year matching dataset)
- `sector`: string (optional benchmark sector filter)
- `size_band`: string (optional benchmark size band filter)
- `measure`: string (`"median"` or `"mean"`, default: `"median"`)

**Response `200 OK` (Tenant Value Available)**:
```json
{
  "tenant_status": "available",
  "tenant_pay_gap": 11.4,
  "measure": "median",
  "benchmark_status": "ok",
  "benchmark_percentiles": {
    "p10": 1.2,
    "p25": 6.8,
    "p50": 13.5,
    "p75": 21.4,
    "p90": 30.1
  },
  "benchmark_n_employers": 482,
  "percentile_band": "p25_to_p50",
  "comparability": [
    "Units: UK benchmark uses hourly pay rate; platform metric uses annual base salary / FTE equivalent.",
    "Population: UK benchmark reflects whole-employer UK payroll; platform reflects active analysed sample.",
    "Definition: Positive value indicates men earn more than women; 0% indicates equal pay; negative indicates women earn more.",
    "Not like-for-like: This reference distribution provides context, not a legal standard of compliance or fairness."
  ],
  "tenant_provenance": "tenant_internal",
  "source": {
    "name": "UK Government Gender Pay Gap Service",
    "licence": "Open Government Licence v3.0 (OGL v3.0)",
    "attribution": "Contains public sector information licensed under the Open Government Licence v3.0."
  }
}
```

**Response `200 OK` (Tenant Value Suppressed by Privacy Rule)**:
```json
{
  "tenant_status": "suppressed",
  "tenant_pay_gap": null,
  "measure": "median",
  "benchmark_status": "ok",
  "benchmark_percentiles": {
    "p10": 1.2,
    "p25": 6.8,
    "p50": 13.5,
    "p75": 21.4,
    "p90": 30.1
  },
  "benchmark_n_employers": 482,
  "percentile_band": "suppressed",
  "comparability": [
    "Units: UK benchmark uses hourly pay rate; platform metric uses annual base salary / FTE equivalent.",
    "Population: UK benchmark reflects whole-employer UK payroll; platform reflects active analysed sample.",
    "Definition: Positive value indicates men earn more than women; 0% indicates equal pay; negative indicates women earn more.",
    "Not like-for-like: This reference distribution provides context, not a legal standard of compliance or fairness."
  ],
  "tenant_provenance": "tenant_internal",
  "source": {
    "name": "UK Government Gender Pay Gap Service",
    "licence": "Open Government Licence v3.0 (OGL v3.0)",
    "attribution": "Contains public sector information licensed under the Open Government Licence v3.0."
  }
}
```

---

### `GET /benchmarks/meta`
Returns reference metadata: available reporting years, available sectors, employer size bands, and total reference records loaded.

**Role**: Admin, Viewer  
**Response `200 OK`**:
```json
{
  "years": [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025],
  "default_year": 2024,
  "sectors": [
    "A - Agriculture, forestry and fishing",
    "B - Mining and quarrying",
    "C - Manufacturing",
    "D - Electricity, gas, steam and air conditioning supply",
    "E - Water supply, sewerage, waste management",
    "F - Construction",
    "G - Wholesale and retail trade",
    "H - Transportation and storage",
    "I - Accommodation and food service activities",
    "J - Information and communication",
    "K - Financial and insurance activities",
    "L - Real estate activities",
    "M - Professional, scientific and technical activities",
    "N - Administrative and support service activities",
    "O - Public administration and defence",
    "P - Education",
    "Q - Human health and social work activities",
    "R - Arts, entertainment and recreation",
    "S - Other service activities"
  ],
  "size_bands": [
    "Less than 250",
    "250 to 499",
    "500 to 999",
    "1000 to 4999",
    "5000 or more"
  ],
  "total_records": 86420,
  "licence": "Open Government Licence v3.0 (OGL v3.0)",
  "attribution": "Contains public sector information licensed under the Open Government Licence v3.0."
}
```

---

## 9. Pay Gap Decomposition (Oaxaca-Blinder)

### `GET /metrics/pay-gap/decomposition`
Computes the twofold Oaxaca-Blinder decomposition of the log compensation gap between two demographic cohorts into explained (observable endowments) and unexplained (coefficients/residuals) components with bootstrap confidence intervals.

**Role**: Admin, Viewer  
**Audit Action**: `PAY_GAP_DECOMPOSITION_VIEWED`  
**Cache**: In-memory Redis / local cache TTL 1800s keyed by `(tenant_id, dataset_id, dimension, group, reference, role)`.  
**Capability Required**: `can_calculate_decomposition: true`

**Query Parameters**:
- `dimension`: string, optional (`"gender"` or `"ethnicity"`, defaults to `"gender"`).
- `group`: string, required (focal group, e.g. `"Female"` or `"Black or African American"`).
- `reference`: string, optional (reference group, e.g. `"Male"` or `"White"`; defaults to cohort with largest headcount if omitted).
- `dataset_id`: string (UUID), optional (defaults to latest active dataset).

**Response `200 OK` (Standard Available Decomposition)**:
```json
{
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "dimension": "gender",
  "focal_group": "Female",
  "reference_group": "Male",
  "status": "available",
  "sample_sizes": {
    "focal_count": 495,
    "reference_count": 7307
  },
  "decomposition_variant": "twofold_reference_coefficients",
  "currency": "USD",
  "total_gap_log": 0.124,
  "total_gap_percent": 11.7,
  "ci_low": 8.2,
  "ci_high": 15.1,
  "explained": {
    "log_diff": 0.076,
    "percent_of_gap": 61.3,
    "ci_low": 42.1,
    "ci_high": 78.4,
    "factors": [
      {
        "factor_group": "Role & Department",
        "variables": ["department_Software Engineering", "department_Data & AI"],
        "log_diff": 0.048,
        "percent_of_gap": 38.7,
        "ci_low": 24.2,
        "ci_high": 53.5
      },
      {
        "factor_group": "Experience & Seniority",
        "variables": ["job_level_Senior", "job_level_Mid-Level", "tenure"],
        "log_diff": 0.028,
        "percent_of_gap": 22.6,
        "ci_low": 11.0,
        "ci_high": 34.2
      }
    ]
  },
  "unexplained": {
    "log_diff": 0.048,
    "percent_of_gap": 38.7,
    "ci_low": 21.6,
    "ci_high": 57.9
  },
  "summary_sentence": "About 61.3% of the gap is associated with differences in role and experience; 38.7% is not explained by the factors in this data.",
  "limitation_disclaimer": "Unexplained does not mean discrimination. It can reflect factors not measured here.",
  "covariates_used": ["department", "job_level", "tenure"],
  "protected_attributes_excluded": ["gender", "ethnicity"],
  "model_diagnostics": {
    "r_squared_focal": 0.382,
    "r_squared_reference": 0.419,
    "n_boot": 1000,
    "seed": 42
  }
}
```

**Response `200 OK` (Insufficient Data / Small Group Guard)**:
```json
{
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "dimension": "gender",
  "focal_group": "Non-binary",
  "reference_group": "Male",
  "status": "insufficient_data",
  "sample_sizes": {
    "focal_count": 18,
    "reference_count": 7307
  },
  "message": "Sample size for focal group (18) is below the minimum threshold of 30 required for reliable econometric decomposition.",
  "limitation_disclaimer": "Unexplained does not mean discrimination. It can reflect factors not measured here."
}
```

**Response `400 Bad Request` (Capability Gated)**:
```json
{
  "error": "Dataset does not possess necessary capabilities for econometric decomposition.",
  "code": "CAPABILITY_UNAVAILABLE",
  "details": {
    "missing_capabilities": ["can_calculate_decomposition"],
    "reason": "Dataset lacks granular explanatory covariates (role, level, or tenure) necessary for Oaxaca-Blinder regression."
  }
}
```

---

## 10. Natural-Language Metrics Assistant

Provides an evidence-constrained, uncertainty-aware natural language interface for querying platform metrics.
The assistant executes caller-scoped read-only tools and validates all generated numbers against tool results.

### `POST /assistant/ask`
Submits a plain-language question about institutional workforce metrics.

**Security**: Bearer JWT (`admin` or `viewer`). Pay-gap data is gated by the caller's `can_view_pay_gap` permission.  
**Rate Limit**: 20 requests per minute per user; 200 requests per day per tenant.  
**Tenant Toggle**: Must be enabled in `Tenant.settings["assistant_enabled"]` (default `false` for `institution_real` datasets).

**Request Body**:
```json
{
  "question": "What is our overall gender pay gap and is it statistically significant?",
  "conversation_id": "4e72c842-8c10-4412-a162-81734a78129e",
  "history": []
}
```

**Response `200 OK` (Standard Grounded Answer)**:
```json
{
  "answer": "According to the latest dataset snapshot (as of 2024-10-15), the median unadjusted gender pay gap is 11.7%, with women earning approximately 88.3 cents per dollar compared to men. The 95% bootstrap confidence interval is [8.2%, 15.1%], indicating that this difference is statistically distinguishable from parity.",
  "status": "ok",
  "grounded": true,
  "tools_called": [
    {
      "tool_name": "get_summary",
      "arguments": {}
    }
  ],
  "citations": [
    {
      "title": "Pay Gap Drilldown",
      "metric": "pay_gap",
      "dimension": "gender",
      "url": "/dashboard/pay-gap?dim=gender"
    }
  ],
  "disclaimer": "AI-generated response grounded exclusively in verified platform metrics. Verify against dashboard.",
  "conversation_id": "4e72c842-8c10-4412-a162-81734a78129e"
}
```

**Response `200 OK` (Abstained / Suppressed Small Group)**:
```json
{
  "answer": "I cannot answer that from the available data. The requested demographic cohort in the Legal & Compliance department contains fewer than 5 individuals and is hidden under platform privacy suppression rules to protect individual confidentiality.",
  "status": "abstained",
  "grounded": true,
  "tools_called": [
    {
      "tool_name": "get_metric_breakdown",
      "arguments": {
        "metric_name": "pay_gap",
        "dimension": "gender",
        "department": "Legal & Compliance"
      }
    }
  ],
  "citations": [],
  "disclaimer": "AI-generated response grounded exclusively in verified platform metrics. Verify against dashboard.",
  "conversation_id": "4e72c842-8c10-4412-a162-81734a78129e"
}
```

**Response `200 OK` (Graceful Degradation / Provider Latency)**:
```json
{
  "answer": "The automated metric assistant is temporarily unavailable due to external service latency. The rest of your platform analytics and dashboards remain fully operational. Please consult the dashboard views directly.",
  "status": "provider_unavailable",
  "grounded": true,
  "tools_called": [],
  "citations": [
    {
      "title": "Overview Dashboard",
      "metric": "overview",
      "dimension": "all",
      "url": "/dashboard"
    }
  ],
  "disclaimer": "AI-generated response grounded exclusively in verified platform metrics. Verify against dashboard.",
  "conversation_id": "4e72c842-8c10-4412-a162-81734a78129e"
}
```

**Response `403 Forbidden` (Tenant Assistant Disabled)**:
```json
{
  "error": "The natural-language assistant is currently disabled for this tenant.",
  "code": "ASSISTANT_DISABLED",
  "details": {
    "reason": "Assistant is disabled by default for institutional datasets until enabled by an administrator."
  }
}
```

---

### `GET /assistant/suggestions`
Returns 3-5 dynamically generated question suggestions based on currently available metrics in the tenant's latest dataset.

**Security**: Bearer JWT (`admin` or `viewer`).  
**Query Parameters**: None.

**Response `200 OK`**:
```json
{
  "suggestions": [
    "What is the overall representation ratio by ethnicity across the institution?",
    "How does our median gender pay gap compare to UK statutory benchmarks?",
    "Are there any active critical disparity alerts?",
    "What factors explain the observed pay gap according to the decomposition?"
  ],
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "as_of_date": "2024-10-15"
}
```

---

## 11. Scenario Simulation

### `POST /simulate`
Runs a multi-year cohort projection model comparing baseline historical trajectory against a policy intervention scenario (adjustable promotion gap closure, attrition rate shifts, and hiring mix targets). Evaluates uncertainty via Monte Carlo sampling (median and 80% confidence bands).

**Security**: Bearer JWT (`admin` or `viewer`). Rate limited to 30 requests/minute. Cached by exact parameter tuple.  
**Capability Gated**: Requires `can_calculate_promotion: true` and `can_calculate_attrition: true`. Cross-sectional public survey datasets return `400 Bad Request`.

**Request Body (`SimulationRequest`)**:
```json
{
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "dimension": "gender",
  "focal_group": "Female",
  "reference_group": "Male",
  "years": 5,
  "n_simulations": 500,
  "seed": 42,
  "promotion_gap_reduction_pct": 50.0,
  "attrition_delta_pct": -2.0,
  "target_hiring_pct": 45.0
}
```

**Field Descriptions**:
- `dataset_id` (UUID, optional): Target dataset. Defaults to latest completed dataset.
- `dimension` (string, required): Demographic dimension (`"gender"` or `"ethnicity"`).
- `focal_group` (string, required): Underrepresented group being analyzed (e.g. `"Female"`).
- `reference_group` (string, optional): Dominant or majority comparison group (e.g. `"Male"`). Auto-inferred if omitted.
- `years` (integer, optional, default `5`): Projection horizon between `1` and `10` years.
- `n_simulations` (integer, optional, default `500`): Monte Carlo iterations between `100` and `2000`.
- `seed` (integer, optional, default `42`): Random seed for reproducible stochastic paths.
- `promotion_gap_reduction_pct` (float, optional, default `0.0`): Percentage of promotion gap to close ($0.0\%$ to $100.0\%$).
- `attrition_delta_pct` (float, optional, default `0.0`): Percentage point shift in focal attrition ($-10.0$ to $+10.0$ points).
- `target_hiring_pct` (float, optional): Target focal group share of new hires ($0.0\%$ to $100.0\%$). If omitted, historical hiring share is held constant.

**Response `200 OK` (`SimulationResponse`)**:
```json
{
  "status": "ok",
  "dimension": "gender",
  "focal_group": "Female",
  "reference_group": "Male",
  "years": 5,
  "n_simulations": 500,
  "seed": 42,
  "disclaimer": "Illustrative scenario, not a forecast.",
  "baseline": [
    {
      "year": 0,
      "representation_median": 0.352,
      "representation_p10": 0.352,
      "representation_p90": 0.352,
      "focal_headcount_median": 158,
      "total_headcount_median": 450,
      "levels": [
        {"level": "Junior", "focal_headcount_median": 70, "total_headcount_median": 150, "representation_median": 0.467, "suppressed": false},
        {"level": "Senior", "focal_headcount_median": 25, "total_headcount_median": 100, "representation_median": 0.250, "suppressed": false}
      ]
    },
    {
      "year": 5,
      "representation_median": 0.364,
      "representation_p10": 0.341,
      "representation_p90": 0.387,
      "focal_headcount_median": 164,
      "total_headcount_median": 450,
      "levels": [
        {"level": "Junior", "focal_headcount_median": 72, "total_headcount_median": 150, "representation_median": 0.480, "suppressed": false},
        {"level": "Senior", "focal_headcount_median": 28, "total_headcount_median": 100, "representation_median": 0.280, "suppressed": false}
      ]
    }
  ],
  "scenario": [
    {
      "year": 0,
      "representation_median": 0.352,
      "representation_p10": 0.352,
      "representation_p90": 0.352,
      "focal_headcount_median": 158,
      "total_headcount_median": 450,
      "levels": [
        {"level": "Junior", "focal_headcount_median": 70, "total_headcount_median": 150, "representation_median": 0.467, "suppressed": false},
        {"level": "Senior", "focal_headcount_median": 25, "total_headcount_median": 100, "representation_median": 0.250, "suppressed": false}
      ]
    },
    {
      "year": 5,
      "representation_median": 0.412,
      "representation_p10": 0.389,
      "representation_p90": 0.436,
      "focal_headcount_median": 185,
      "total_headcount_median": 450,
      "levels": [
        {"level": "Junior", "focal_headcount_median": 78, "total_headcount_median": 150, "representation_median": 0.520, "suppressed": false},
        {"level": "Senior", "focal_headcount_median": 35, "total_headcount_median": 100, "representation_median": 0.350, "suppressed": false}
      ]
    }
  ],
  "assumptions": {
    "baseline_promotion_rates": {"Female": 0.082, "Male": 0.145},
    "scenario_promotion_rates": {"Female": 0.1135, "Male": 0.145},
    "baseline_attrition_rates": {"Female": 0.120, "Male": 0.105},
    "scenario_attrition_rates": {"Female": 0.100, "Male": 0.105},
    "baseline_hiring_mix": {"Female": 0.380, "Male": 0.620},
    "scenario_hiring_mix": {"Female": 0.450, "Male": 0.550},
    "job_levels": ["Junior", "Mid-Level", "Senior", "Executive"]
  },
  "not_modelled": [
    {
      "group": "Non-binary",
      "reason": "Observed count (n=3) is below privacy suppression threshold (k=5); transition rates cannot be estimated without disclosure."
    }
  ]
}
```

**Response `400 Bad Request` (Capability Gated)**:
```json
{
  "error": "Dataset capabilities do not permit scenario simulation (requires longitudinal promotion and attrition history; public survey datasets lack longitudinal tracking).",
  "code": "SIMULATION_CAPABILITY_GATED"
}
```

---

## 12. Inclusion Reports (On-Demand & Scheduled)

Generates accessible, privacy-protected executive Inclusion Reports in **PDF** and **DOCX** formats from the platform's aggregate service layer. Strict RBAC (`admin` role only), small-cell suppression ($k < 5$), and multi-tenant isolation are enforced end-to-end. No individual-level records are ever queried or included.

### `POST /reports`
Enqueues an asynchronous background job to compile and render an Inclusion Report for the caller's institution.

**Security**: Bearer JWT (`admin` role required; returns `403 Forbidden` for `viewer`). Rate limited to 10 requests/minute per admin. Audit-logged (`REPORT_REQUESTED`, followed by `REPORT_GENERATED` or `REPORT_FAILED`).

**Request Body (`ReportGenerateRequest`)**:
```json
{
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "period_label": "FY 2024 Q4 Review",
  "sections": [
    "executive_summary",
    "kpis",
    "charts",
    "decomposition",
    "benchmarks",
    "alerts",
    "data_protection",
    "methodology",
    "limitations"
  ],
  "formats": ["pdf", "docx"],
  "confirm_aggregate_only": true
}
```

**Response `202 Accepted` (`ReportResponse`)**:
```json
{
  "id": "8c9b4d12-1e3a-4b56-9a78-112233445566",
  "tenant_id": "b1fd9fc1-b794-4469-a634-01442ce95042",
  "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
  "title": "Demo University — Inclusion & Equity Report (FY 2024 Q4 Review)",
  "period_label": "FY 2024 Q4 Review",
  "status": "queued",
  "trigger_type": "on_demand",
  "data_provenance": "synthetic_demo",
  "sections": ["executive_summary", "kpis", "charts", "decomposition", "benchmarks", "alerts", "data_protection", "methodology", "limitations"],
  "formats": ["pdf", "docx"],
  "suppressed_groups_count": null,
  "error_message": null,
  "download_links": null,
  "expires_at": "2027-12-07T00:00:00Z",
  "created_at": "2026-12-07T18:45:00Z",
  "completed_at": null
}
```

---

### `GET /reports`
Lists past Inclusion Reports for the caller's institution that remain within the tenant's configured retention period (`Tenant.settings.data_retention_months`, default 12 months).

**Security**: Bearer JWT (`admin` role required).  
**Query Parameters**:
- `limit` (integer, default `20`, max `100`)
- `offset` (integer, default `0`)

**Response `200 OK` (`ReportListResponse`)**:
```json
{
  "items": [
    {
      "id": "8c9b4d12-1e3a-4b56-9a78-112233445566",
      "tenant_id": "b1fd9fc1-b794-4469-a634-01442ce95042",
      "dataset_id": "cb25c63e-4a2c-47f8-bb90-77e68d16bf93",
      "title": "Demo University — Inclusion & Equity Report (FY 2024 Q4 Review)",
      "period_label": "FY 2024 Q4 Review",
      "status": "succeeded",
      "trigger_type": "on_demand",
      "data_provenance": "synthetic_demo",
      "sections": ["executive_summary", "kpis", "charts", "decomposition", "benchmarks", "alerts", "data_protection", "methodology", "limitations"],
      "formats": ["pdf", "docx"],
      "suppressed_groups_count": 3,
      "error_message": null,
      "download_links": {
        "pdf": "/reports/8c9b4d12-1e3a-4b56-9a78-112233445566/download?format=pdf&expires=1796670000&signature=...",
        "docx": "/reports/8c9b4d12-1e3a-4b56-9a78-112233445566/download?format=docx&expires=1796670000&signature=...",
        "expires_at": "2026-12-07T19:00:00Z"
      },
      "expires_at": "2027-12-07T00:00:00Z",
      "created_at": "2026-12-07T18:45:00Z",
      "completed_at": "2026-12-07T18:45:03Z"
    }
  ],
  "total": 1,
  "retention_months": 12
}
```

---

### `GET /reports/{id}`
Retrieves the current job status (`queued`, `running`, `succeeded`, `failed`), metadata, error summary (if failed), and fresh expiring signed download links (`TTL = 15 minutes`).

**Security**: Bearer JWT (`admin` role required; strictly scoped to `current_user.tenant_id`).  
**Response `200 OK`**: Same object schema as item in `GET /reports`.

---

### `GET /reports/{id}/download`
Streams the generated accessible PDF (`application/pdf`) or DOCX (`application/vnd.openxmlformats-officedocument.wordprocessingml.document`) artifact.

**Security**:
1. Bearer JWT (`admin` role required).
2. Strict Tenant Isolation (`report.tenant_id == current_user.tenant_id`).
3. Expiring HMAC-SHA256 Signed Parameters:
   - `format`: `"pdf"` or `"docx"`
   - `expires`: Unix epoch seconds
   - `signature`: Hex-encoded HMAC-SHA256 over `"{report_id}:{tenant_id}:{format}:{expires}"`
4. Audit-logged (`REPORT_DOWNLOADED`).

**Errors**:
- `403 Forbidden`: Caller is not an admin, belongs to another tenant, link is expired (`REPORT_LINK_EXPIRED`), or signature is invalid (`REPORT_INVALID_SIGNATURE`).
- `404 Not Found`: Report or requested artifact format does not exist or has expired beyond retention.

---

### `GET /reports/schedule` & `PUT /reports/schedule`
Reads or configures the optional idempotent monthly automatic report generation schedule for the tenant.

**Security**: Bearer JWT (`admin` role required). Audit-logged (`REPORT_SCHEDULE_UPDATED`).

**Request/Response Body (`ReportScheduleConfig`)**:
```json
{
  "enabled": true,
  "day_of_month": 1,
  "hour_utc": 6,
  "sections": [
    "executive_summary",
    "kpis",
    "charts",
    "decomposition",
    "benchmarks",
    "alerts",
    "data_protection",
    "methodology",
    "limitations"
  ],
  "formats": ["pdf", "docx"]
}
```









