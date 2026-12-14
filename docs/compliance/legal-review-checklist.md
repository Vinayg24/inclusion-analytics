# Legal Review & Jurisdictional Regulatory Checklist

> **Last reviewed**: 2026-11-22  
> **Applies to version**: v1.0.0 (API v0.1.0)  
> **Status**: DRAFT - needs human and legal review  
> **Institutional Legal Counsel**: [PLACEHOLDER: Legal Counsel Name / Firm]  
> **Assigned Compliance Reviewer**: [PLACEHOLDER: Compliance Officer]  

---

> [!IMPORTANT]
> **MANDATORY LEGAL DISCLAIMER**  
> **Current requirements must be confirmed with a qualified lawyer; this document does not state what the law requires.**  
> The software engineering team and technical documentation authors are not licensed legal practitioners. This checklist identifies technical processing operations within the platform so that legal counsel can evaluate applicable statutory obligations.

---

## 1. Applicable Statutory & Regulatory Frameworks to Evaluate

Institutions deploying the Inclusion Analytics Platform operate in diverse jurisdictions. Institutional legal counsel must confirm the platform's deployment against relevant data privacy, labor, and non-discrimination statutes, including but not limited to:

1. **India**: Digital Personal Data Protection Act, 2023 (DPDP Act, 2023) and its associated implementation rules.
2. **European Union & United Kingdom**: General Data Protection Regulation (GDPR / UK GDPR) and national labor protection laws.
3. **United States**: Equal Employment Opportunity Commission (EEOC) guidance, Title VII of the Civil Rights Act of 1964 Uniform Guidelines on Employee Selection Procedures, state automated employment decision tool regulations (e.g. NYC Local Law 144), and state privacy acts (e.g. CCPA/CPRA).
4. **Other Jurisdictions**: Applicable national, state, or provincial data protection and employment equity legislation in the deployer's operating territory.

*(The team makes no representations regarding statutory interpretations of the above frameworks).*

---

## 2. Comprehensive Legal Review Action Items

All items below require independent review by licensed legal counsel.

| # | Processing Domain | Platform Technical Implementation | Legal Questions to Confirm | Status | Legal Review Notes |
|---|---|---|---|---|---|
| **1** | **Lawful Basis for Processing** | Platform processes institutional HR demographic and employment records for analytics and turnover modeling. | Confirm whether legitimate interest, employment contract necessity, statutory duty, or employee consent serves as the lawful basis in the relevant jurisdiction. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **2** | **Pre-Upload Notice & Institutional Authority** | Enforces affirmative modal consent (`POST /privacy/consent`) where admin certifies authority and de-identification prior to upload. Stored with SHA-256 text hash. | Verify whether the administrator's affirmative notice legally binds the institution and satisfies statutory notice duties to workforce data subjects. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **3** | **Employee-Monitoring & Labor Union Rules** | System tracks department-level metrics and provides pseudonymous turnover risk bands for retention support. | Determine whether predictive turnover analytics constitutes "employee monitoring" triggering works council / trade union co-determination, consultation, or notification duties. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **4** | **Special Categories / Sensitive Personal Data** | Processes demographic attributes (gender, ethnicity) solely for aggregate parity metrics. Protected attributes are excluded from ML training features. | Confirm conditions and legal justifications under applicable law for processing sensitive personal data / special category demographic data for diversity auditing. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **5** | **Automated Decision-Making (ADM) & Profiling** | Model outputs are strictly advisory decision-support. Individual-level adverse employment actions are contractually prohibited in terms of service. | Confirm whether generating risk bands constitutes regulated "profiling" or "automated decision-making", and verify the legal sufficiency of the human-in-the-loop operational policy. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **6** | **Disparate Impact & Title VII Selection Rules** | Promotion model shows an empirical ethnicity parity ratio of `0.7694` and a TPR gap of `0.2317` (`docs/fairness-audit.md`). | Evaluate whether using promotion risk predictions as advisory input exposes the institution to disparate impact liability under employment non-discrimination statutes. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **7** | **Cross-Border Data Transfers** | Data is hosted on PostgreSQL and Redis instances. Cloud infrastructure region is configurable (`[PLACEHOLDER: Hosting Cloud Region]`). | Confirm whether hosting infrastructure involves international data transfers outside the home jurisdiction, and determine if standard contractual clauses (SCCs) or data localization rules apply. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **8** | **Data Retention & Storage Limitation** | Configurable tenant retention window (`12` months default, range `1` to `84` months). Multi-stage scheduled purge for expired datasets (`DELETE /privacy/retention/purge`). | Confirm statutory employment record retention minimums and maximums (e.g. tax, labor dispute, or discrimination claim limitation periods) versus privacy storage limitation principles. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **9** | **Data Subject Rights (Access & Erasure)** | Supports employee erasure (`DELETE /privacy/employees/{employee_ref}`) and data export (`GET /privacy/export`). Aggregated metrics are preserved. | Verify whether employee deletion requests require purging historical aggregate statistics, and whether the pseudonymous reference identifier meets statutory right-to-be-forgotten standards. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **10** | **Statutory Breach Notification Duties** | Incident response plan outlines breach detection signals, session revocation, and immutable audit logs. | Determine statutory breach reporting notification deadlines to supervisory authorities and affected data subjects (e.g. 72 hours under GDPR, specific hours under DPDP rules). | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **11** | **Subprocessor & Vendor Contracts** | System dependencies include PostgreSQL, Redis, Vercel frontend hosting, and CDN assets (`docs/compliance/subprocessors.md`). | Review and execute Data Processing Agreements (DPAs) and Business Associate Agreements with all third-party hosting and infrastructure vendors. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |
| **12** | **Accountability & Audit Trail Evidence** | Immutable PostgreSQL audit log protected by trigger `trg_audit_log_no_delete`. Records all logins, uploads, invites, and erasures. | Confirm whether the technical audit log structure satisfies legal evidence preservation and regulatory accountability obligations. | Status: not reviewed | [PLACEHOLDER: Legal Counsel Findings] |

---

## 3. Legal Review Sign-Off Block

| Role | Signatory Name | Organization / Firm | Date | Formal Disposition |
|---|---|---|---|---|
| **External Privacy Counsel** | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | Status: not reviewed |
| **Employment / Labor Counsel** | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | Status: not reviewed |
| **Institutional DPO / CISO** | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER] | Status: not reviewed |

