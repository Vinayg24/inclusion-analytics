# Security Incident Response & Data Breach Management Plan

> **Last reviewed**: 2026-11-22  
> **Applies to version**: v1.0.0 (API v0.1.0)  
> **Status**: DRAFT - needs human and legal review  
> **Incident Response Commander**: [PLACEHOLDER: Security Incident Lead]  
> **Data Protection Officer / Privacy Lead**: [PLACEHOLDER: DPO Contact Email]  
> **Legal Counsel Contact**: [PLACEHOLDER: Legal Counsel Hotline / Email]  

---

## 1. Overview & Objectives

This document outlines the standard operating procedures for detecting, containing, investigating, and reporting security incidents and personal data breaches within the Inclusion Analytics Platform.

The core objectives are:
1. Rapidly identify anomalous access patterns, credential stuffing, or exfiltration attempts.
2. Contain threats immediately using platform architectural controls without destroying forensic evidence.
3. Preserve audit trails and logs required for forensic analysis and statutory reporting.
4. Notify affected institutions, regulatory authorities, and data subjects within legally mandated timeframes.

---

## 2. Real-Time Breach Detection Signals

The platform relies on the following empirical logging and alerting mechanisms implemented in code:

| Detection Signal | Technical Implementation & Location | Normal Baseline | Incident Trigger Condition |
|---|---|---|---|
| **Brute-Force Account Lockouts** | [`inclusion-analytics/backend/app/routers/auth.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/routers/auth.py#L80-L115) | $< 2$ failed attempts / day | 5 consecutive failures within 15 minutes (`failed_login_attempts >= 5`); account locked for 15m. Logged as `LOGIN_FAILED_LOCKOUT`. |
| **Refresh Token Family Reuse** | [`inclusion-analytics/backend/app/routers/auth.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/routers/auth.py#L180-L225) | Zero token reuse | Presentation of an expired, already rotated, or revoked refresh token. Entire session family (`family_id`) invalidated immediately. Logged as `AUTH_TOKEN_REUSE_DETECTED`. |
| **Audit Log Tamper Aborts** | Database trigger `trg_audit_log_no_delete` in PostgreSQL schema | Zero exceptions | Any SQL query attempting `DELETE` or `UPDATE` on `audit_log` table raises an immediate PostgreSQL exception and aborts transaction. |
| **Bulk Scraping & Rate Limit Exceeded** | [`inclusion-analytics/backend/app/middleware/security.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/middleware/security.py) and [`app/core/limiter.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/core/limiter.py) | Steady traffic $< 60$ req/min | Rapid 429 errors on `/privacy/export` ($> 10$ exports/min), `/ml/explain/{ref}` ($> 30$ req/min), or general endpoints ($> 120$ req/min). |
| **Cross-Tenant Access Violations** | Multi-tenant tenant ID filtering across all domain routers | Zero violations | A user attempting to request an `employee_ref`, `dataset_id`, or `alert_id` belonging to a foreign tenant. Results in 404 Not Found and logged as `ACCESS_DENIED_CROSS_TENANT`. |
| **Large Payload Floods (DoS)** | `RequestSizeLimitMiddleware` in [`app/middleware/security.py`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/inclusion-analytics/backend/app/middleware/security.py#L79-L110) | Payload $< 15$ MB | Repeated HTTP 413 `REQUEST_ENTITY_TOO_LARGE` events indicating denial-of-service attempts. |

---

## 3. Incident Severity Classification Matrix

| Severity Level | Operational Definition | Example Scenarios | Initial Response SLA |
|---|---|---|---|
| **SEV-1: Critical** | Confirmed unauthorized exfiltration of employee data, cross-tenant data leak, or total platform compromise. | Database compromise, exposed secret key used to forge tokens, unauthorized bulk dump of `employees` table. | **Immediate (< 1 hour)** |
| **SEV-2: High** | Compromise of an individual administrative account or localized denial-of-service affecting a tenant. | Compromised admin password without MFA, multiple successful logins from uncharacteristic IPs, repeated token theft. | **< 2 hours** |
| **SEV-3: Medium** | Suspicious automated activity, brute-force spikes, or rate-limiter breaches without confirmed account compromise. | Coordinated credential-stuffing attack hitting lockout thresholds, repetitive 429 errors from suspicious CIDRs. | **< 8 hours** |
| **SEV-4: Low** | Minor security anomaly, non-exploitable bug report, or routine configuration discrepancy. | User forgotten password lockout, certificate renewal warning, benign dependency vulnerability report. | **< 24 hours** |

---

## 4. Immediate Technical Containment Procedures

When a SEV-1 or SEV-2 incident is declared, the Technical Lead must execute the following containment runbook:

### Procedure A: Invalidate Active User & Tenant Sessions
To instantly terminate hijacked sessions or compromised tokens:
1. **Single User Invalidation**:
   - Call API endpoint: `POST /auth/logout-all` (using admin token).
   - Or directly in database:
     ```sql
     UPDATE sessions SET revoked = TRUE WHERE user_id = '<COMPROMISED_USER_ID>';
     ```
2. **Tenant-Wide Session Revocation**:
   ```sql
   UPDATE sessions 
   SET revoked = TRUE 
   WHERE user_id IN (SELECT id FROM users WHERE tenant_id = '<TARGET_TENANT_ID>');
   ```

### Procedure B: Rotate Platform Cryptographic Secrets
If application secret keys (`SECRET_KEY`) or database passwords are suspected of exposure:
1. Generate new 256-bit cryptographically secure secret:
   ```bash
   openssl rand -hex 32
   ```
2. Update `SECRET_KEY` in environment variables / secrets manager.
3. Restart application containers (`docker compose restart backend` or container service restart).
   *Note: Rotating `SECRET_KEY` immediately invalidates all existing JWT access tokens platform-wide.*

### Procedure C: Administrative Tenant Quarantine
If a specific tenant account is compromised or active abuse is occurring:
1. Suspend institutional access by setting user accounts to inactive:
   ```sql
   UPDATE users SET is_active = FALSE WHERE tenant_id = '<TARGET_TENANT_ID>';
   ```
2. The platform's authentication middleware (`get_current_user`) immediately blocks all incoming requests from inactive users with HTTP 401 Unauthorized.

### Procedure D: Database Point-in-Time Restoration
In the event of accidental data destruction, ransomware, or catastrophic corruption:
1. Isolate the database cluster from application traffic.
2. Restore from the most recent immutable PostgreSQL snapshot / Write-Ahead Log (WAL) archive.
3. Run schema verification script: `python -c "from app.database import Base, engine; ..."`
4. Verify audit log continuity and record the restoration event.

---

## 5. Incident Response Roles & Responsibilities

| Role | Primary Responsibilities | Assigned Individual / Contact |
|---|---|---|
| **Incident Commander (IC)** | Leads triage, declares severity level, coordinates technical stream, and makes operational containment decisions. | [PLACEHOLDER: Security Operations Lead] |
| **Technical Lead** | Executes containment procedures, revokes tokens, analyzes logs, and identifies root cause vulnerabilities. | [PLACEHOLDER: Lead Backend Engineer] |
| **Privacy / DPO Lead** | Evaluates data protection impact, assesses personal data exposure scope, and coordinates statutory reporting. | [PLACEHOLDER: Data Protection Officer] |
| **Legal Counsel** | Directs communications under attorney-client privilege, confirms statutory notification deadlines, and reviews public notices. | [PLACEHOLDER: Legal Counsel / Firm] |
| **Communications Lead** | Coordinates institutional notices to affected enterprise customers, administrators, and press (if necessary). | [PLACEHOLDER: Communications Officer] |

---

## 6. Statutory Notification Timeline Template

> [!WARNING]
> **LEGAL CONFIRMATION REQUIRED**  
> Notification deadlines vary significantly by jurisdiction and contractual terms. The deadlines below represent working operational benchmarks; **actual statutory deadlines must be confirmed with legal counsel**.

```
[00:00:00] Incident Detection & Triage
     │
     ▼
[00:01:00] Severity Declared & Containment Initiated (Revoke Sessions / Quarantine)
     │
     ▼
[00:04:00] Initial Forensic Scoping & Personal Data Impact Assessment
     │
     ▼
[CONFIRM WITH LEGAL: e.g. Within 6-72 Hours] ──► Regulatory Authority Breach Notice
     │                                            (e.g. CERT-In / DPDP Board / EU DPA)
     ▼
[CONFIRM WITH LEGAL: e.g. Without Undue Delay] ──► Affected Institutional Tenants Notified
     │
     ▼
[CONFIRM WITH LEGAL] ──► Individual Data Subjects Notified (if high risk to rights)
```

### Statutory Regulatory Notification Worksheets
- **India (DPDP Act, 2023 & CERT-In)**: [CONFIRM WITH LEGAL: Confirm reporting window and mandatory CERT-In 6-hour cybersecurity reporting requirement].
- **European Union (GDPR Art. 33/34)**: [CONFIRM WITH LEGAL: Confirm 72-hour supervisory authority notification requirement and individual communication triggers].
- **United States State Breach Notification Laws**: [CONFIRM WITH LEGAL: Confirm individual state notification timelines (typically 30-45 days) and attorney general notices].

---

## 7. Forensic Evidence Preservation Protocols

To ensure evidence remains admissible for legal proceedings, law enforcement, or insurance audits:
1. **Audit Trail Snapshots**: Immediately take a read-only logical dump of the `audit_log` table:
   ```bash
   pg_dump -h $DB_HOST -U $DB_USER -t audit_log -F c -f audit_log_evidence_$(date +%s).dump inclusion_db
   ```
2. **Reverse Proxy & Load Balancer Logs**: Archive HTTP access logs containing client IP addresses, user agents, and request URIs.
3. **Container State**: Preserve running container memory and filesystem diffs before destroying or restarting infected pods.
4. **Chain of Custody**: Maintain an evidence log documenting who collected each artifact, SHA-256 hashes of disk images, and where files are securely stored.

---

## 8. Post-Incident Review (PIR) Template

*To be completed within 5 business days following resolution of any SEV-1 or SEV-2 incident.*

### 1. Incident Metadata
- **Incident ID**: `INC-[YEAR]-[NUMBER]`
- **Severity Level**: `SEV-[1/2/3/4]`
- **Incident Commander**: `[Name]`
- **Date & Time of Detection**: `YYYY-MM-DD HH:MM UTC`
- **Date & Time of Containment**: `YYYY-MM-DD HH:MM UTC`
- **Total Duration of Exposure**: `[Hours / Days]`

### 2. Executive Summary
- *Brief 2-3 paragraph non-technical summary of what occurred, why it happened, and what data was involved.*

### 3. Root Cause Analysis (5 Whys)
- **Why 1**: 
- **Why 2**: 
- **Why 3**: 
- **Why 4**: 
- **Why 5 (Root Cause)**: 

### 4. Personal Data & Institutional Impact
- Total employee records accessed or exfiltrated: `[Number or 'Confirmed Zero']`
- Demographic or compensation data involved: `[Yes/No - Detail fields]`
- Number of institutional tenants affected: `[Number]`

### 5. Corrective & Preventive Actions (CAPA)
| Action Item | Technical Owner | Target Completion Date | Ticket / PR Reference |
|---|---|---|---|
| [Corrective Action 1] | [Name] | [Date] | [Link] |
| [Preventive Action 2] | [Name] | [Date] | [Link] |

### 6. Sign-Off & Approvals
- **Incident Commander**: `___________________________` Date: `__________`
- **Lead Counsel**: `___________________________` Date: `__________`
- **Data Protection Officer**: `___________________________` Date: `__________`

