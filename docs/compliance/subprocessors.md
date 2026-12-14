# Third-Party Subprocessors & Infrastructure Vendors

> **Last reviewed**: 2026-11-22  
> **Applies to version**: v1.0.0 (API v0.1.0)  
> **Status**: DRAFT - needs human and legal review  
> **Procurement & Vendor Management Lead**: [PLACEHOLDER: Vendor Management Lead]  
> **Data Protection Officer / Privacy Lead**: [PLACEHOLDER: DPO Contact Email]  

---

## 1. Subprocessor Evaluation & Technical Scope

This document provides a complete inventory of every third-party service, hosting provider, external CDN, and infrastructure dependency utilized by the Inclusion Analytics Platform.

Derivation methodology:
- Scanned all backend dependencies in [`inclusion-analytics/backend/requirements.txt`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/requirements.txt).
- Scanned all frontend dependencies in [`inclusion-analytics/frontend/package.json`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/frontend/package.json).
- Audited Content Security Policy (CSP) origins in [`inclusion-analytics/backend/app/middleware/security.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/middleware/security.py).
- Inspected container specifications in `docker-compose.yml`.

---

## 2. Active Third-Party Subprocessors & Service Providers

| Subprocessor / Service | Processing Purpose | Category of Data Handled | Personal Data / PII Scrubbed? | Hosting / Processing Region | DPA & Contractual Status |
|---|---|---|---|---|---|
| **Cloud Database Hosting (PostgreSQL)** | Persistent storage of institutional tenants, user accounts, employee demographic records, metrics, ML predictions, and audit logs. | All database tables: user emails, password hashes, pseudonymised employee references, demographic attributes, salaries, risk scores. | Direct identifiers (names, SSNs) prohibited at ingestion. Data is pseudonymised. | [PLACEHOLDER: Cloud Provider / Region, e.g. AWS eu-west-1 / Mumbai] | [PLACEHOLDER: Contract status not reviewed / DPA required] |
| **Cloud In-Memory Store (Redis)** | Rate limiting token buckets, active session metadata, and temporary cached metric summary responses. | User IDs, client IP addresses, session identifiers, aggregated metric counts. Zero raw employee rows. | Yes. No direct personal identifiers stored in Redis. | [PLACEHOLDER: Cloud Provider / Region, e.g. AWS eu-west-1 / Mumbai] | [PLACEHOLDER: Contract status not reviewed / DPA required] |
| **Vercel Inc.** | Hosting and content delivery for Next.js 14 frontend web application (`frontend/`). | End-user browser IP addresses, request headers, client-side route navigation. Does not store database data. | Yes. Application data passes over HTTPS; Vercel edge does not persist database records. | [PLACEHOLDER: Vercel Global Edge Network / US-East] | [PLACEHOLDER: Contract status not reviewed / DPA required] |
| **jsDelivr CDN (`cdn.jsdelivr.net`)** | Serves static assets for interactive API documentation (Swagger UI JavaScript and CSS bundles on `/docs` and `/redoc`). | Client browser IP addresses and user agents when loading `/docs`. | Yes. Zero platform data or employee records are transmitted. | Global CDN | [PLACEHOLDER: Public Open Source CDN / No DPA] |
| **FastAPI / Tiangolo CDN (`fastapi.tiangolo.com`)** | Serves static favicon icon asset for Swagger UI documentation. | Client browser IP address when requesting favicon. | Yes. Zero platform data transmitted. | Global CDN | [PLACEHOLDER: Public CDN / No DPA] |
| **Docker Hub / Container Registry** | Hosts public base container images (`python:3.11-slim`, `node:20-alpine`) used during build and deployment. | Software binaries only. Zero customer data handled. | N/A (Build-time only). Zero runtime data handled. | Global Registry | [PLACEHOLDER: Standard terms of service] |
| **GitHub Inc. (GitHub Actions)** | Source code repository and Continuous Integration (CI) test execution runner. | Source code and synthetic unit test fixtures. Zero production customer data handled. | N/A (CI test suite uses synthetic mock data only). | Global / United States | [PLACEHOLDER: Enterprise GitHub Agreement] |

---

## 3. Disclosures: Services Explicitly NOT Implemented

To prevent misunderstandings during compliance and vendor audits, the following common SaaS services are **NOT** integrated into the platform codebase:

1. **Error Tracking & Telemetry (e.g. Sentry, Datadog, Rollbar)**:
   - **Status**: **NOT IMPLEMENTED**.
   - **Evidence**: `sentry-sdk` is not present in `requirements.txt` or `package.json`. No unhandled exceptions or stack traces are transmitted to external monitoring vendors. All logging is handled locally via standard library `logging` and structured log formatters.
2. **Third-Party Email Delivery (e.g. SendGrid, AWS SES, Mailgun, Postmark)**:
   - **Status**: **NOT IMPLEMENTED**.
   - **Evidence**: The application currently has no outbound SMTP or transactional email API client configured. User invitations and password recovery are handled via direct administrator links or in-app modals.
3. **Third-Party Product Analytics / Tracking (e.g. Google Analytics, Mixpanel, Segment, Hotjar)**:
   - **Status**: **NOT IMPLEMENTED**.
   - **Evidence**: Zero analytics tracking scripts or tracking pixels are included in Next.js layouts or HTML templates. No user behavioral telemetry is transmitted to third parties.
4. **Third-Party LLM / External AI APIs (e.g. OpenAI, Anthropic, Google Cloud Vertex AI)**:
   - **Status**: **OPTIONAL SUBPROCESSOR (CONFIGURABLE; DEFAULT OFF FOR INSTITUTIONAL DATA)**.
   - **Architecture & Scoping**: The Natural-Language Metrics Assistant (`/assistant/ask`) operates via a provider-agnostic client configured by environment variables (`ASSISTANT_PROVIDER`, `ASSISTANT_API_KEY`, `ASSISTANT_BASE_URL`). In local developer and CI test environments, the default is an offline deterministic rule provider (`ASSISTANT_PROVIDER=mock`) with zero outbound network calls.
   - **Default-Off for Institutional Data**: For tenants with live institutional data provenance (`institution_real`), the assistant is disabled by default and requires explicit opt-in activation by an institutional tenant administrator in Tenant Settings.
   - **Zero PII Transmission**: Prompts contain strictly sanitized aggregate numbers returned by read-only platform tools (`get_summary`, `get_metric_breakdown`, `get_trend`, `get_definition`, `get_alerts_summary`, `get_benchmark`). No employee names, individual employee IDs (`EMP-`, `SO-`), individual salaries, or small demographic cohorts ($< 5$) are ever sent to external LLM providers.
   - **Contractual Requirements**: When an institution opts to connect an external commercial LLM provider, an enterprise DPA with zero-retention / non-training terms must be in place.

---

## 4. Vendor Management & Subprocessor Lifecycle Rules

Institutions deploying the platform must adhere to the following governance rules before introducing new third-party services:

1. **Advance Privacy Review**: Any proposed integration (e.g. adding Sentry or SendGrid) must undergo a documented Data Protection Impact Assessment (DPIA) review prior to implementation.
2. **Data Processing Agreement (DPA)**: A binding DPA incorporating Standard Contractual Clauses (SCCs) or local jurisdictional equivalents must be executed with the vendor.
3. **Data Localization Verification**: For jurisdictions requiring domestic storage (e.g. India DPDP Act guidelines or EU banking regulations), hosting regions for PostgreSQL and Redis must be pinned to compliant domestic data center regions.
4. **Inventory Re-Review Trigger**: Adding or replacing any dependency in `requirements.txt` or `package.json` that transmits data externally requires immediate update of this document and notification to institutional tenants.

