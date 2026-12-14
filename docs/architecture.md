# Inclusion Analytics Platform — System Architecture & Flow

This document details the multi-tenant architecture, data pipelines, machine learning explainability flows, privacy guardrails, and alert engine of the Inclusion Analytics platform.

---

## 1. End-to-End System Flow (Mermaid Diagram)

```mermaid
flowchart TD
    subgraph Client["Client Browser (React 18 / Next.js App Router)"]
        UI_Admin["Admin UI: Upload, Risk Insights, Alerts, Settings"]
        UI_Viewer["Viewer UI: Aggregate Metrics, Global Importance"]
    end

    subgraph BFF["Next.js BFF (Backend For Frontend)"]
        BFF_Auth["Auth Middleware (JWT validation, Role Check)"]
        BFF_Proxy["API Proxy (/api/ml, /api/alerts, /api/datasets)"]
    end

    subgraph Backend["FastAPI Backend Service"]
        API_Router["FastAPI Routers (/datasets, /ml, /alerts, /metrics)"]
        RateLimiter["SlowAPI Rate Limiter (30 req/min on /explain)"]
        AuthRBAC["RBAC & Tenant Isolation Filter"]
        AuditService["Audit Logger (Immutable Append-Only)"]
        
        subgraph Pipeline["Ingestion & Evaluation Pipeline"]
            UploadHandler["CSV Ingestion & Schema Validation"]
            MetricWorker["Metric Engine (Pay, Promotion, Repr.)"]
            ML_Client["ML Client Adapter (Circuit Breaker)"]
            AlertService["Alert Rules Engine (7 Rules)"]
        end
    end

    subgraph ML_Engine["Platform ML & Explainability Core (/ml)"]
        FeatureEng["Platform Feature Engineering (Salary medians, tenure)"]
        Model_Pipeline["Platform XGBoost Pipeline (Platform Features Only)"]
        TreeSHAP["SHAP TreeExplainer (Additive log-odds)"]
        PrivacyMask["Small-Cell Masker (n < 5 Suppression)"]
        FactorFormatter["Non-Causal Plain Language Generator"]
    end

    subgraph DataStore["Data Tier"]
        PG[("PostgreSQL 16: Multi-Tenant Scoped Tables")]
        RedisCache[("Redis 7: Session Tokens & Result Caching")]
    end

    %% Client to BFF
    UI_Admin -->|HTTPS| BFF_Auth
    UI_Viewer -->|HTTPS| BFF_Auth
    BFF_Auth --> BFF_Proxy

    %% BFF to FastAPI
    BFF_Proxy -->|Bearer JWT| API_Router
    API_Router --> RateLimiter
    RateLimiter --> AuthRBAC
    AuthRBAC --> AuditService

    %% Data Ingestion Flow
    AuthRBAC --> UploadHandler
    UploadHandler -->|Raw Employee Data| PG
    UploadHandler -->|Trigger Pipeline| MetricWorker
    
    %% Metrics & ML Execution
    MetricWorker -->|Demographic Metrics| PG
    MetricWorker --> ML_Client
    ML_Client --> FeatureEng
    FeatureEng --> Model_Pipeline
    Model_Pipeline -->|Probabilities & Risk Bands| TreeSHAP
    TreeSHAP --> FactorFormatter
    FactorFormatter --> PrivacyMask

    %% ML Output to DB
    PrivacyMask -->|Predictions & Waterfall| PG
    
    %% Alert Engine Evaluation
    MetricWorker --> AlertService
    PrivacyMask --> AlertService
    AlertService -->|Threshold Comparison & Dedupe| PG

    %% Audit Log Persistence
    AuditService -->|Audit Events| PG
    AuditService --> RedisCache

    %% Styling
    classDef client fill:#FFFBF2,stroke:#07518A,stroke-width:2px;
    classDef backend fill:#EAF1F7,stroke:#0A1B2C,stroke-width:2px;
    classDef ml fill:#FFF0D5,stroke:#A14607,stroke-width:2px;
    classDef datastore fill:#F0FDF4,stroke:#1E7A3C,stroke-width:2px;

    class UI_Admin,UI_Viewer client;
    class API_Router,RateLimiter,AuthRBAC,AuditService,UploadHandler,MetricWorker,ML_Client,AlertService backend;
    class FeatureEng,Model_Pipeline,TreeSHAP,PrivacyMask,FactorFormatter ml;
    class PG,RedisCache datastore;
```

---

## 2. Architectural Subsystems

### 2.1 Multi-Tenant Isolation
- **Tenant Scope Enforcement**: Every database table includes an indexed `tenant_id: UUID` foreign key.
- **Query Scoping**: All SQLAlchemy queries explicitly filter by `where(Model.tenant_id == current_user.tenant_id)`.
- **Cross-Tenant Guardrail**: When an administrative user requests a resource (such as `/ml/explain/{employee_ref}` or `/alerts/{id}`) that does not belong to their tenant, the system returns a standard `404 Not Found` rather than leaking resource existence.

### 2.2 Machine Learning Ingestion & Inference
- **Platform Schema Restriction**: The platform model (`attrition_platform_v1.0.0.joblib` and `promotion_platform_v1.0.0.joblib`) consumes only HR fields present in tenant uploads:
  `department`, `job_level`, `tenure`, `salary`, `promoted_flag`, and derived features (`salary_vs_job_level_median`, `tenure_bucket`, `time_since_hire`).
- **Protected Attribute Exclusion**: Demographic fields (`gender`, `ethnicity`, `race`, `age`) are strictly prohibited from entering the scikit-learn preprocessing pipeline or model training steps. Protected attributes are retained in a separate audit-only dataframe joined solely for post-hoc algorithmic fairness evaluations.
- **Graceful Degradation**: The `ml_client` adapter wraps ML inference inside a circuit breaker (`CircuitBreaker`). If the ML engine fails or becomes unavailable, endpoints return HTTP 200 with `state: "model_unavailable"`. ML failures never crash the backend or trigger a 500 Internal Server Error.

### 2.3 Mathematical Explainability (TreeSHAP)
- **Local Explanations**: Uses `shap.TreeExplainer` on the underlying XGBoost booster.
- **Guaranteed Additivity**: Computes additive feature attributions in margin (log-odds) space:
  $$\text{margin} = \text{base\_log\_odds} + \sum_{i=1}^M \phi_i$$
  $$\hat{p} = \sigma\left(\text{base\_log\_odds} + \sum_{i=1}^M \phi_i\right)$$
  The waterfall steps in probability space account for base probability, top-N factor contributions, and a remainder step matching the exact predicted probability within $1 \times 10^{-4}$.
- **Non-Causal Language**: Factor explanations are generated using strict correlational templates (e.g., *"is statistically associated with"*, *"correlates with"*). Causal phrases (*"because"*, *"caused by"*, *"leads to"*) are strictly forbidden and enforced by CI test suites.

### 2.4 Statistical Privacy & Small-Cell Suppression
- **Suppression Threshold ($n < 5$)**: Any demographic subgroup or department with fewer than 5 individuals is masked:
  - Aggregate risk summaries mask counts for small departments and display a hatched pattern labelled *"Hidden (< 5 people)"*.
  - Alert rules never trigger for cohorts with $n < 5$, preventing re-identification of individual employees.
  - Secondary (complementary) suppression is applied to row and column totals to prevent subtraction leakage.
- **Anti-Scraping Protection**: The individual explain endpoint `/ml/explain/{employee_ref}` is protected by a 30 req/min rate limit and requires Administrator authorization. Every access generates an immutable audit record.

