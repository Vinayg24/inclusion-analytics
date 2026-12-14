# Data Protection Impact Assessment (DPIA Lite)

> **Last reviewed**: 2026-11-22  
> **Applies to version**: v1.0.0 (API v0.1.0)  
> **Status**: DRAFT - needs human and legal review  
> **Institution**: [PLACEHOLDER: Institution Legal Entity Name]  
> **Assessor**: [PLACEHOLDER: Name, Technical Privacy Lead / Architect]  
> **Reviewer**: [PLACEHOLDER: Data Protection Officer / Legal Counsel]  

---

## 1. Executive Risk Summary

This document provides a Data Protection Impact Assessment (DPIA Lite) evaluating the processing of workforce demographic and employment records within the Inclusion Analytics Platform. It identifies potential data protection risks, evaluates technical and organizational safeguards implemented in code, and notes residual risks requiring institutional policy.

| # | Risk Area | Pre-Mitigation | Controls Implemented (Code & Tests) | Residual Risk | Proposed Owner |
|---|---|:---:|---|:---:|---|
| **R1** | Re-identification & Small-Group Inference | **HIGH** | Strict $k < 5$ primary cell suppression, secondary complementary masking, no cell suppression override in UI. Enforced in `services/metrics_service.py:312`, tested in `tests/test_ingestion_and_suppression.py`. | **LOW** | [PLACEHOLDER: Privacy Lead] |
| **R2** | Misuse of Individual Predictions | **HIGH** | Predictions restricted to Admin role; raw probabilities suppressed in favor of broad risk bands (`Low`, `Medium`, `High`); tenant-wide toggle to disable explanations; advisory-only disclaimer. Enforced in `middleware/rbac.py`, tested in `tests/test_privacy_safety_suite.py`. | **MEDIUM** | [PLACEHOLDER: HR Policy Lead] |
| **R3** | Discrimination & Disparate Impact | **HIGH** | Protected attributes (`gender`, `ethnicity`) strictly excluded from ML training features; automated proxy screening; algorithmic fairness audit pipeline (Fairlearn). Enforced in `ml/src/features.py`, tested in `ml/tests/test_fairness.py`. | **MEDIUM** | [PLACEHOLDER: Institutional Equity Officer] |
| **R4** | Model Error & Over-Reliance | **HIGH** | Decision-support disclaimer on all views; strict ban on causal phrasing ("associated with", never "caused by"); calibrated probability thresholds. Enforced in `ml/src/contract.py`, tested in `tests/test_privacy_safety_suite.py`. | **MEDIUM** | [PLACEHOLDER: Academic / HR Leadership] |
| **R5** | Unauthorized Access & Privilege Escalation | **HIGH** | Argon2/bcrypt hashing, JWT access/refresh token rotation with family reuse revocation, account lockout (5 failed attempts), optional TOTP 2FA. Enforced in `services/auth_service.py`, tested in `tests/test_security_hardening.py`. | **LOW** | [PLACEHOLDER: IT Security Lead] |
| **R6** | Cross-Tenant Data Leakage | **CRITICAL** | Strict foreign key query filtering on `tenant_id` on all database operations; separate tenant uploads; no pooled cross-institution training sets. Enforced in `middleware/jwt_auth.py`, tested in `tests/test_privacy_controls.py`. | **LOW** | [PLACEHOLDER: Chief Technology Officer] |
| **R7** | External Data Breach | **CRITICAL** | Formula-injection sanitization, TLS encryption in transit, CORS restriction, CSP headers, rate limiting (slowapi). Enforced in `middleware/security.py`, tested in `tests/test_security_hardening.py`. | **LOW** | [PLACEHOLDER: Chief Information Security Officer] |
| **R8** | Insider Misuse (Admin Data Extraction) | **HIGH** | Tamper-evident append-only audit log protected by PostgreSQL trigger `trg_audit_log_no_delete`; rate-limited export endpoint; zero PII in audit records. Enforced in `services/audit_service.py`, tested in `tests/test_audit_log_and_exports.py`. | **MEDIUM** | [PLACEHOLDER: Internal Auditor] |
| **R9** | Excessive Data Retention | **MEDIUM** | Per-institution retention window (1–60 months, default 12m); automated scheduled purge job; optional retention of aggregate metrics only; 7-day cooling off. Enforced in `services/privacy_service.py`, tested in `tests/test_privacy_controls.py`. | **LOW** | [PLACEHOLDER: Records Manager] |
| **R10**| Synthetic-vs-Real Data Confusion | **MEDIUM** | Explicit "Data Provenance" badge in UI ("Demo Data" vs "Your Data"); model card and limitations document disclosing benchmark boundaries. Enforced in `src/app/settings/privacy/page.tsx`, tested in `tests/privacy.test.tsx`. | **LOW** | [PLACEHOLDER: Analytics Product Lead] |

---

## 2. Description of Processing Operations

The platform processes institutional workforce datasets to compute aggregate inclusion metrics and identify structural retention risks.

```mermaid
flowchart LR
    A["Admin Uploads HRIS\n(CSV/XLSX)"] --> B["Pre-Upload Consent\n& Authority Check"]
    B --> C["Schema & Macro Validation\n(parsers.py)"]
    C --> D[("Encrypted PostgreSQL\n(Multi-Tenant Table)")]
    D --> E["Aggregation Engine\n(k < 5 Suppression)"]
    D --> F["Platform ML Model\n(TreeSHAP Explanations)"]
    E --> G["Aggregate Dashboard\n(Admin & Viewer)"]
    F --> H["Local Factor Explanations\n(Admin Only)"]
    G --> I["Export Data Bundle\n(Sanitized ZIP)"]
    D --> J["Retention Purge Job\n(1-60 Months)"]
```

### 2.1 Ingestion & Consent Check
1. An authenticated institutional administrator uploads an HRIS file (`.csv` or `.xlsx`).
2. Before ingestion, the platform verifies affirmative consent acknowledging institutional authority and dataset pseudonymisation (`POST /privacy/consent`, enforced in `app/routers/datasets.py:48`).
3. File headers and contents are checked against MIME magic bytes, macro definitions, decompression limits, and formula injection characters (`app/utils/parsers.py:55`). Direct personal identifiers (names, SSN, personal contact details) are not supported in the ingestion schema.

### 2.2 Storage & Partitioning
Data is stored in relational tables partitioned by `tenant_id`. Access control separates the `admin` role (full dataset controls, ML explanations, audit inspection) from the `viewer` role (read-only access to aggregate dashboards; strictly blocked from raw data, individual predictions, and privacy controls).

### 2.3 Aggregation & Disclosure Control
Workforce representation, compensation pay gaps, promotion velocity, and attrition rates are computed across departments, job levels, and demographic groups. Any sub-cohort with fewer than 5 individuals ($k < 5$) is systematically suppressed (`value = None`). Secondary complementary suppression is calculated to prevent derivation via row/column marginal totals (`app/services/metrics_service.py:340`).

### 2.4 Machine Learning & Decision Support
The platform evaluates an employee record through a gradient-boosted decision tree (`attrition_platform_v1.0.0`). Protected demographic attributes (`gender`, `ethnicity`) are **never used as features**. Inference outputs are converted into categorical risk bands (`Low`, `Medium`, `High`). Explanations are computed via TreeSHAP and phrased using strictly non-causal language (`ml/src/contract.py:120`).

---

## 3. Necessity & Proportionality Assessment

1. **Why Demographic Data is Processed**:  
   Measuring systemic workplace disparities, unadjusted gender pay gaps, and promotion velocity differentials is mathematically impossible without collecting demographic categorization fields (`gender`, `ethnicity`).
2. **Data Minimization Safeguards**:  
   - Direct personal identifiers are excluded. Only pseudonymised internal employee references (`employee_id`) are stored.
   - Protected demographic attributes are used strictly for aggregate benchmarking and fairness auditing; they are completely excluded from the machine learning inference pipeline (`ml/src/features.py:42`).
   - Raw compensation figures are never shown to Viewers; only aggregate ratios and masked subgroup indices are displayed.
3. **Suppression Invariant**:  
   The $k < 5$ suppression threshold is immutable in the user interface and cannot be lowered by institutional administrators (`tests/test_privacy_controls.py::test_suppression_threshold_invariant`).

---

## 4. Comprehensive Risk Register & Control Verification

### Risk 1: Re-identification & Small-Group Inference ($k < 5$)
- **Threat**: In specialized or small departments, demographic breakdown (e.g., "1 female senior engineer") could allow an observer to infer salary or attrition risk.
- **Pre-Mitigation Risk**: **HIGH** (Likelihood: High, Impact: High)
- **Controls Implemented**:
  - `services/metrics_service.py`: Automated primary suppression for any cohort where `group_size < 5`.
  - `services/metrics_service.py`: Secondary complementary suppression masks a second cell in the distribution to block algebraic deduction from unit totals.
  - `config.py:119`: `privacy_suppression_threshold = 5` (environment-enforced minimum).
- **Verification Evidence**: `tests/test_ingestion_and_suppression.py::test_suppression_rule_threshold_boundary`, `test_complementary_suppression_protects_single_hidden_cell`.
- **Residual Risk**: **LOW**.
- **Owner**: `[PLACEHOLDER: Lead Privacy Engineer]`

---

### Risk 2: Misuse of Individual Predictions for Punitive HR Decisions
- **Threat**: An HR administrator might use an individual's "High Attrition Risk" score to deny a promotion, withhold compensation, or justify termination.
- **Pre-Mitigation Risk**: **HIGH** (Likelihood: Medium, Impact: High)
- **Controls Implemented**:
  - `middleware/rbac.py`: Viewers have zero access to `/ml/predictions` or `/ml/explain/{ref}` (HTTP 403).
  - `services/ml_service.py`: Raw continuous probabilities ($0.0 - 1.0$) are suppressed from list views; only coarse categorical bands (`Low`, `Medium`, `High`) are shown.
  - `services/privacy_service.py:170`: Tenant-level toggle allows institutions to permanently disable individual explanations across the organization.
  - `docs/responsible-ai.md`: Prominent notice that model outputs are non-binding decision-support indicators, not automated performance determinations.
- **Verification Evidence**: `tests/test_privacy_safety_suite.py::TestEndpointPrivacyAndSafetyScans`, `tests/test_privacy_controls.py::test_viewer_blocked_from_all_privacy_controls`.
- **Residual Risk**: **MEDIUM** (Requires ongoing institutional human training).
- **Owner**: `[PLACEHOLDER: VP Human Resources / People Operations]`

---

### Risk 3: Discrimination and Algorithmic Disparate Impact
- **Threat**: The model might learn historical institutional inequities and reinforce disparate treatment against historically marginalized groups.
- **Pre-Mitigation Risk**: **HIGH** (Likelihood: Medium, Impact: High)
- **Controls Implemented**:
  - `ml/src/features.py`: Protected demographic attributes (`gender`, `ethnicity`) are strictly excluded from feature extraction.
  - `ml/src/fairness.py`: Automated mutual information scanning flags input features with statistical proxy association ($\text{MI} \ge 0.05$).
  - `ml/src/audit.py`: Fairlearn disparity pipeline evaluates Demographic Parity Ratios and Equal Opportunity Gaps across groups ($N \ge 30$).
- **Verification Evidence**: `ml/tests/test_ml_regression.py`, `docs/fairness-audit.md`.
- **Residual Risk**: **MEDIUM** (Historical compensation patterns may retain subtle proxy correlations).
- **Owner**: `[PLACEHOLDER: Chief Diversity Officer / Legal Counsel]`

---

### Risk 4: Model Error, Over-Reliance & Hallucinated Causality
- **Threat**: Operators assume a high score means an employee definitely plans to quit, or assume fixing a top SHAP factor (e.g., tenure) guarantees retention.
- **Pre-Mitigation Risk**: **HIGH** (Likelihood: High, Impact: Medium)
- **Controls Implemented**:
  - `ml/src/contract.py`: Banned causal vocabulary engine blocks words like "caused by", "drives turnover because", enforcing strictly observational terms ("associated with", "observed alongside").
  - `ml/src/contract.py`: Mandatory statutory disclaimer appended to all explanation responses (`DISCLAIMER_TEXT`).
  - `docs/model-card.md`: Calibration metrics (Brier score: `0.1284`) and AUC bounds (`0.6085`) published transparently.
- **Verification Evidence**: `tests/test_privacy_safety_suite.py::TestNonCausalExplanationFormatting`.
- **Residual Risk**: **MEDIUM** (Requires user education on statistical correlation).
- **Owner**: `[PLACEHOLDER: HR Analytics Director]`

---

### Risk 5: Unauthorized Access & Privilege Escalation
- **Threat**: External attackers or unauthorized institutional staff access sensitive workforce compensation or demographic data.
- **Pre-Mitigation Risk**: **HIGH** (Likelihood: Medium, Impact: High)
- **Controls Implemented**:
  - `services/auth_service.py`: Password hashing with bcrypt/Argon2 (minimum 12 characters).
  - `middleware/jwt_auth.py`: Short-lived access tokens (15 minutes); refresh token rotation with cryptographic family reuse revocation.
  - `middleware/security.py`: Account lockout after 5 failed login attempts (15-minute lock window).
  - Optional TOTP two-factor authentication (`app/core/totp.py`).
- **Verification Evidence**: `tests/test_security_hardening.py::test_brute_force_throttling`, `test_refresh_token_rotation_and_reuse_detection`.
- **Residual Risk**: **LOW**.
- **Owner**: `[PLACEHOLDER: Head of Information Security]`

---

### Risk 6: Cross-Tenant Data Leakage
- **Threat**: Organization A accidentally or maliciously accesses datasets, metrics, or alerts belonging to Organization B.
- **Pre-Mitigation Risk**: **CRITICAL** (Likelihood: Low, Impact: Critical)
- **Controls Implemented**:
  - `dependencies.py` & `middleware/jwt_auth.py`: Every database transaction enforces `tenant_id` scoping derived strictly from the authenticated JWT token.
  - Database schema enforces foreign key cascade deletion and index partitioning per tenant.
  - Zero cross-tenant data pooling in ML training: platform models use fixed benchmark pipelines; tenant uploads are never mixed into common training sets.
- **Verification Evidence**: `tests/test_ingestion_and_suppression.py::test_dataset_tenant_isolation`, `tests/test_privacy_controls.py::test_delete_institution_completeness`.
- **Residual Risk**: **LOW**.
- **Owner**: `[PLACEHOLDER: Chief Technology Officer]`

---

### Risk 7: External Data Breach
- **Threat**: Database or server compromise leading to bulk exfiltration of employee records.
- **Pre-Mitigation Risk**: **CRITICAL** (Likelihood: Low, Impact: Critical)
- **Controls Implemented**:
  - `middleware/security.py`: HTTP security headers enforced (HSTS, CSP, X-Frame-Options: DENY, X-Content-Type-Options: nosniff).
  - `app/utils/parsers.py`: Formula injection neutralization escapes dangerous cell prefixes (`=`, `+`, `-`, `@`).
  - `app/core/limiter.py`: Strict rate limiting applied to sensitive endpoints (e.g. `/privacy/export` limited to 5/hour).
  - Direct PII omitted at intake (no names or national identification numbers).
- **Verification Evidence**: `tests/test_security_hardening.py::test_upload_attacks`, `test_security_headers_present`.
- **Residual Risk**: **LOW**.
- **Owner**: `[PLACEHOLDER: CISO]`

---

### Risk 8: Insider Misuse & Bulk Exfiltration
- **Threat**: A rogue institutional administrator downloads bulk workforce records without authorization.
- **Pre-Mitigation Risk**: **HIGH** (Likelihood: Low, Impact: High)
- **Controls Implemented**:
  - `services/audit_service.py`: Append-only audit log records every export, erasure, explanation access, and settings change.
  - Database trigger `trg_audit_log_no_delete` prohibits deletion of audit log entries.
  - `/privacy/export`: Generates aggregate bundles only; individual-level predictions and explanations are strictly excluded from exports (`privacy_service.py:350`).
- **Verification Evidence**: `tests/test_audit_log_and_exports.py`, `tests/test_privacy_controls.py::test_privacy_export_bundle_contains_no_individual_data`.
- **Residual Risk**: **MEDIUM**.
- **Owner**: `[PLACEHOLDER: Internal Audit Director]`

---

### Risk 9: Excessive Data Retention & Dormant Data Exposure
- **Threat**: Institutional datasets remain on cloud servers indefinitely long after analytical utility ceases.
- **Pre-Mitigation Risk**: **MEDIUM** (Likelihood: High, Impact: Medium)
- **Controls Implemented**:
  - `services/privacy_service.py`: Configurable retention period (1–60 months, default 12m).
  - `app/routers/privacy.py`: Scheduled purge job permanently deletes expired raw rows, predictions, and explanations past retention.
  - Upload history UI displays "Data kept until <date>" with a warning banner 30 days prior to purge (`src/app/upload/page.tsx:1240`).
  - Mandatory 7-day cooling-off window for institutional account deletion (`privacy_service.py:460`).
- **Verification Evidence**: `tests/test_privacy_controls.py::test_retention_purge_and_dry_run`, `test_cooling_off_and_cancel_flow`.
- **Residual Risk**: **LOW**.
- **Owner**: `[PLACEHOLDER: Records & Retention Manager]`

---

### Risk 10: Synthetic Benchmark vs. Real Data Misunderstanding
- **Threat**: Leadership assumes the 60.8% AUC benchmark accuracy was achieved on their own university's physical staff rather than benchmark training data.
- **Pre-Mitigation Risk**: **MEDIUM** (Likelihood: Medium, Impact: Medium)
- **Controls Implemented**:
  - `src/app/settings/privacy/page.tsx`: Prominent "Data Provenance" badge distinguishing "Demo Data (1,500 Synthetic Rows)" from "Your Institutional Data".
  - `docs/limitations.md`: Transparently discloses that benchmark performance cannot be claimed for unseen institutional staff without localized validation.
- **Verification Evidence**: `inclusion-analytics/frontend/src/tests/privacy.test.tsx`.
- **Residual Risk**: **LOW**.
- **Owner**: `[PLACEHOLDER: Product Manager]`

---

## 5. Risks That Are NOT Adequately Mitigated Yet

The following privacy and security risks cannot be fully resolved through software controls alone and require institutional policy, legal review, and physical governance:

1. **Background-Knowledge Re-identification in Micro-Cohorts**:
   - *Limitation*: While cohorts with fewer than 5 members are masked, an observer with specialized external knowledge (e.g. knowing who the only male administrative assistant in a 6-person department is) could theoretically infer department-level attributes.
   - *Required Action*: Institutional HR policies must strictly prohibit employees from attempting correlation attacks or re-identification.
2. **Absence of Differential Privacy Noise Injection**:
   - *Limitation*: The current platform implements deterministic cell suppression ($k$-anonymity) and secondary masking. It does not add Laplace or Gaussian noise to aggregate outputs.
   - *Required Action*: Legal and technical counsel must evaluate whether deterministic suppression satisfies local regulatory thresholds for the institution's jurisdiction.
3. **Out-of-Band Data Handling & Physical Screenshots**:
   - *Limitation*: Once an authorized Administrator views an explanation or exports a sanitized data bundle, software cannot prevent them from printing, taking physical photographs, or saving files to unmanaged endpoints.
   - *Required Action*: Endpoint security (MDM), DLP policies, and administrator confidentiality agreements must be enforced by institutional IT.
4. **Third-Party Subprocessor Contracts**:
   - *Limitation*: Subprocessors (hosting, database, Redis, Vercel) have not completed individual institutional legal contract reviews.
   - *Required Action*: Legal counsel must execute Data Processing Addenda (DPAs) with each vendor before live personal workforce data is uploaded.

---

## 6. DPIA Sign-Off Placeholder Block

*This assessment must be signed and approved by qualified institutional personnel prior to production deployment.*

```
================================================================================
INSTITUTIONAL DPIA APPROVAL RECORD
================================================================================
Institution Name       : [PLACEHOLDER: e.g. State University System]
Date of Assessment     : [PLACEHOLDER: YYYY-MM-DD]
Target Deployment Env  : [PLACEHOLDER: Staging / Production]

1. Technical Lead Sign-Off:
   Name      : [PLACEHOLDER]
   Role      : [PLACEHOLDER: e.g. Lead Security Architect]
   Signature : [PLACEHOLDER]    Date: [PLACEHOLDER]

2. Privacy Officer / Legal Counsel Sign-Off:
   Name      : [PLACEHOLDER]
   Role      : [PLACEHOLDER: e.g. Data Protection Officer]
   Signature : [PLACEHOLDER]    Date: [PLACEHOLDER]
   Decision  : [ ] APPROVED   [ ] REJECTED   [ ] APPROVED WITH CONDITIONS

Conditions / Required Actions:
[PLACEHOLDER: Add specific jurisdictional requirements or remediation items]
================================================================================
```

