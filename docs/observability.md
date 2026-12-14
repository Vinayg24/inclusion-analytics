# Platform Observability, Monitoring & Reliability Architecture

> **Last reviewed**: 2026-11-23  
> **Applies to version**: v1.0.0 (API v0.1.0)  
> **Status**: Production Verified  
> **Telemetry Architecture**: Structured JSON Logging, Prometheus Metrics, Sentry (PII-Scrubbed)  

---

## 1. Observability Architecture Overview

The Inclusion Analytics Platform implements a defense-in-depth observability stack designed for multi-tenant SaaS environments processing sensitive HR and demographic data.

```
┌────────────────────────────────────────────────────────────────────────┐
│                          DISTRIBUTED REQUEST TRACE                     │
└────────────────────────────────────────────────────────────────────────┘
  Frontend (Next.js 14)
    │  Generates or forwards `X-Request-ID: req_fe_<timestamp>_<hex>`
    ▼
  FastAPI Reverse Proxy / Security Middlewares
    │  `RequestIDMiddleware` sets contextvars `current_request_id`
    │  `PrometheusMetricsMiddleware` records rate, latency, and status
    ▼
  Domain Routers & Background Tasks
    │  Propagates `request_id` into background worker context
    │  `SensitiveDataScrubberFilter` redacts PII before output
    ▼
  Structured JSON Logs & Prometheus Scrape Target
    ├── Stdout Stream: JSON formatted single-line records
    ├── Prometheus Registry: `/metrics` exposition format
    └── Sentry Error Reporter: `before_send` PII neutralization hook
```

---

## 2. Structured JSON Logging & Request ID Propagation

### 2.1 Context-Aware Correlation (`X-Request-ID`)
Correlation IDs are propagated end-to-end across the processing lifecycle:
1. **Frontend Client**: [`inclusion-analytics/frontend/src/lib/apiClient.ts`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/frontend/src/lib/apiClient.ts) automatically attaches an `X-Request-ID` header to all outgoing requests if not already provided.
2. **Backend Middleware**: [`app/middleware/request_id.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/middleware/request_id.py) extracts or generates the identifier, binds it to thread-safe `contextvars.ContextVar`, and echoes it back in the HTTP response headers.
3. **Background Tasks**: Long-running jobs (e.g. `_background_recompute` in [`app/routers/datasets.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/routers/datasets.py)) inherit the parent request's correlation ID, ensuring all asynchronous ingestion and ML scoring logs share the originating trace token.

### 2.2 Production JSON Log Format
In production and staging environments (`ENVIRONMENT=production`), logs are emitted to `stdout` as single-line JSON objects:
```json
{
  "timestamp": "2026-11-23T00:22:31.408210+00:00",
  "level": "INFO",
  "logger": "app.services.audit_service",
  "message": "Audit event recorded: action=USER_LOGIN_FAILED user=[REDACTED] tenant=null",
  "request_id": "bench_50_0",
  "tenant_id": "null"
}
```

### 2.3 Strict PII & Credential Log Scrubber
The platform's root logging handler is equipped with [`SensitiveDataScrubberFilter`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/core/log_scrubber.py), enforcing automated redaction before log records touch stdout or disk:
- **Authentication Tokens**: JWTs (`eyJ...`) replaced with `[REDACTED_JWT]`; Bearer tokens replaced with `Bearer [REDACTED_TOKEN]`.
- **Passwords & Keys**: Matches on `password`, `secret`, `token`, `totp_secret`, `recovery_hash` replaced with `[REDACTED]`.
- **Direct Identifiers**: Email addresses replaced with `[REDACTED_EMAIL]`; SSNs with `[REDACTED_SSN]`; credit cards with `[REDACTED_CARD]`.
- **Compensation Figures**: Exact salary and wage numbers matching `salary|compensation|annual_pay` replaced with `[REDACTED_COMPENSATION]`.
- **Protected Attributes**: Demographic features matching `gender|ethnicity|race|disability_status` replaced with `[REDACTED_PROTECTED_ATTRIBUTE]`.
- **Small-Group Headcounts**: Subgroup headcounts below the privacy threshold ($k < 5$) replaced with `[REDACTED_SMALL_CELL]`.

---

## 3. Sentry Error Tracking with Privacy Guardrails

Sentry integration is implemented in [`inclusion-analytics/backend/app/core/sentry.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/core/sentry.py) and frontend configuration scripts:

### 3.1 Privacy Guardrails in `before_send`
All exceptions intercepted by Sentry pass through a mandatory `sentry_before_send` hook:
1. **Header Stripping**: `Authorization`, `Cookie`, `Set-Cookie`, and `X-CSRF-Token` headers are scrubbed.
2. **Body & Query String Scrubbing**: Regex filters neutralize email addresses, tokens, passwords, and demographic feature values.
3. **User Anonymization**: `send_default_pii=False` is enforced. User context objects contain only pseudonymous user IDs (`user.id`), with email, IP address, and names completely omitted.
4. **Breadcrumb Filtering**: SQL queries and breadcrumb messages are scrubbed of string literals.

### 3.2 Release Tagging & Environment Tracking
- **Backend Release**: `inclusion-analytics-backend@0.1.0`
- **Frontend Release**: `inclusion-analytics-frontend@0.1.0`
- **Environment**: Configured via `ENVIRONMENT` (`production`, `staging`, `development`).

### 3.3 Verifying Sentry in Staging (Without Data Leaks)
To verify that Sentry captures exceptions in staging without leaking sensitive customer records:
1. Execute the synthetic verification probe endpoint:
   ```bash
   curl -X POST "https://staging.example.com/debug/sentry-test" \
     -H "Content-Type: application/json"
   ```
2. The endpoint triggers a synthetic `SentryVerificationTestError("Sentry synthetic verification probe executed successfully. Zero PII transmitted.")`.
3. Check the Sentry dashboard to confirm event receipt, verifying:
   - Event tags: `verification_type=staging_probe`, `environment=staging`.
   - Headers: `Authorization` is `[REDACTED]`.
   - User: Contains only `{"id": "test_verifier"}` with no email or IP.

---

## 4. Prometheus Operational Metrics (`GET /metrics`)

The platform exposes an internal Prometheus scraping endpoint [`GET /metrics`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/routers/health.py) instrumented in [`app/core/metrics.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/core/metrics.py).

### Registered Metrics Catalog

| Metric Name | Type | Labels | Description |
|---|---|---|---|
| `http_requests_total` | Counter | `method`, `handler`, `status` | Total count of HTTP requests processed by endpoint and response code. |
| `http_request_duration_seconds` | Histogram | `method`, `handler` | Latency distribution with buckets from 5ms to 10s. |
| `http_requests_in_progress` | Gauge | `method`, `handler` | Current concurrency / in-flight requests per handler. |
| `background_job_duration_seconds` | Histogram | `job_type`, `status` | Execution time of background tasks (e.g. `DATASET_METRICS_RECOMPUTE`). |
| `background_job_queue_depth` | Gauge | `job_type` | Number of currently queued or executing background jobs. |
| `cache_hits_total` | Counter | `cache_type` | Total cache hits (Redis metrics cache, session cache). |
| `cache_misses_total` | Counter | `cache_type` | Total cache misses. |
| `model_scoring_duration_seconds` | Histogram | `model_name`, `model_version` | Local ML model inference latency in seconds. |
| `circuit_breaker_state` | Gauge | `service_name` | State of circuit breaker: `0`=CLOSED, `1`=HALF_OPEN, `2`=OPEN. |

### Access Control
In production environments, `GET /metrics` is restricted to internal loopback (`127.0.0.1`), private cluster subnets (`10.x.x.x`), or requests carrying the administrative `X-Internal-Token` header.

---

## 5. Health & Readiness Probes

The application distinguishes between liveness (process alive) and readiness (ready to serve traffic):

### 5.1 Liveness Probe (`GET /health`)
- **Purpose**: Fast, non-blocking check used by Kubernetes or Docker health checks to determine if the container needs restarting.
- **Behavior**: Returns `200 OK` immediately if the event loop is responsive.
```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

### 5.2 Readiness Probe (`GET /ready`)
- **Purpose**: Comprehensive dependency validation used by load balancers to gate incoming user traffic.
- **Components Validated**:
  1. **PostgreSQL**: Executes `SELECT 1` on active connection pool.
  2. **Redis**: Pings Redis cluster with 0.5s socket timeout.
  3. **ML Component**: Verifies model warmup and circuit breaker state.
  4. **Database Migrations**: Compares current database `alembic_version` against Alembic script head revision (`0007_privacy_and_data_controls`).
- **Status Codes**: Returns `200 OK` when all critical dependencies are ready; returns `503 Service Unavailable` if database or migrations are unready.

---

## 6. Reliability & Fault-Tolerance Controls

### 6.1 Retries with Exponential Backoff & Circuit Breaker
- **Implementation**: [`app/core/resilience.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/core/resilience.py).
- **Circuit Breaker Pattern**: Three states (`CLOSED`, `OPEN`, `HALF_OPEN`). Tripping threshold defaults to 3 consecutive failures with a 30-second recovery cooldown.
- **Fast-Fail Fallback**: If the ML component or Redis trips, requests fail fast to graceful fallback values (`state: "model_unavailable"`, in-memory rate limiting) rather than exhausting thread pools.

### 6.2 Background Job Tracking & Watchdog
- **Implementation**: [`app/core/job_tracker.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/core/job_tracker.py).
- **Lifecycle Tracking**: States transition through `queued` -> `running` -> `succeeded` | `failed`.
- **Stale Job Watchdog**: A background watchdog periodically identifies any job stuck in `running` status longer than 10 minutes (`stale_threshold_seconds=600.0`). It terminates the task, records `WATCHDOG_STALE_JOB_TIMEOUT`, and reconciles the dataset record in the database.

### 6.3 Idempotency Keys on Uploads
- **Implementation**: [`app/middleware/idempotency.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/middleware/idempotency.py).
- **Behavior**: Administrators pass an `Idempotency-Key` header with file uploads.
  * In-progress duplicate requests are rejected with `409 Conflict` (`REQUEST_IN_PROGRESS`).
  * Completed duplicate requests immediately replay the cached HTTP response (`X-Cache-Lookup: HIT`), preventing duplicate employee row creation.

### 6.4 Database Connection Pool Configuration
- **Implementation**: [`app/database.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/database.py).
- **Pool Sizing**:
  * `pool_size = 20`: Baseline steady-state connection pool.
  * `max_overflow = 40`: Burst capacity for traffic spikes (total 60 connections).
  * `pool_pre_ping = True`: Tests connection validity before issuing queries to discard dead sockets.
  * `pool_recycle = 300`: Automatically recycles connections every 5 minutes to prevent stateful connection decay.
  * `pool_timeout = 30.0`: Prevents infinite queuing under saturated pools.

### 6.5 Safe Deployment Migration Guidelines
To ensure zero-downtime deployments when applying Alembic migrations:
1. **Additive Schema Changes**: Always add columns as `nullable=True` or with server defaults. Never drop columns or rename existing columns in a single deploy step.
2. **Non-Blocking Indexes**: In production PostgreSQL, create indexes concurrently (`CREATE INDEX CONCURRENTLY`) to prevent locking table writes.
3. **Separate Data Migrations**: Heavy data transformations must run in asynchronous background tasks, not inside Alembic migration transaction blocks.

