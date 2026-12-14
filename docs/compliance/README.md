# Inclusion Analytics Platform — Compliance & Data Governance Documentation

> **Last reviewed**: 2026-11-22  
> **Applies to version**: v1.0.0 (API v0.1.0)  
> **Status**: DRAFT - needs human and legal review  
> **Platform Governance Lead**: [PLACEHOLDER: Name / Role]  

---

## 1. Compliance Architecture & Documentation Index

This directory houses the compliance, privacy engineering, and data governance documentation for the Inclusion Analytics Platform. 

Every statement in these documents describes the **real, current implementation** in code, database schemas, and configuration. Features not implemented in code are explicitly marked as "not implemented". Unverified institutional details or legal determinations are marked with `[PLACEHOLDER]` tags.

```
docs/compliance/
├── README.md                   ◄── This document (Index, governance, and placeholder registry)
├── data-inventory.md           ◄── Complete attribute-level schema catalog (19 database tables)
├── dpia-lite.md                ◄── Data Protection Impact Assessment & 10-point risk register
├── responsible-ai.md           ◄── AI ethics, non-causal SHAP usage, real fairness metrics, HR checklist
├── legal-review-checklist.md   ◄── Unreviewed statutory checklist for licensed legal counsel
├── incident-response.md        ◄── Breach detection signals, severity tiers, and containment runbooks
└── subprocessors.md            ◄── Audited inventory of 3rd-party hosting, database, and CDN services
```

---

## 2. Document Relationships & Governance Flow

The documentation suite operates as an interconnected regulatory defense and risk management system:

```
                      ┌─────────────────────────┐
                      │   data-inventory.md     │
                      │  (What data is stored)  │
                      └────────────┬────────────┘
                                   │
               ┌───────────────────┼───────────────────┐
               ▼                                       ▼
    ┌────────────────────┐                  ┌────────────────────┐
    │    dpia-lite.md    │                  │  subprocessors.md  │
    │  (Risks & controls │                  │(Where data travels)│
    │   for processing)  │                  └────────────────────┘
    └──────────┬─────────┘                             │
               │                                       │
               ├───────────────────┐                   │
               ▼                   ▼                   ▼
    ┌────────────────────┐  ┌─────────────┐  ┌────────────────────┐
    │ responsible-ai.md  │  │  incident-  │  │   legal-review-    │
    │(Model safeguards & │  │response.md  │  │    checklist.md    │
    │ non-causal policy) │  │ (Contain-   │  │ (Counsel review of │
    │                    │  │   ment)     │  │  all legal bases)  │
    └────────────────────┘  └─────────────┘  └────────────────────┘
```

1. **[`data-inventory.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/compliance/data-inventory.md)** establishes the ground-truth technical scope: every field across all 19 database tables, access permissions, UI exposure, and retention rules.
2. **[`dpia-lite.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/compliance/dpia-lite.md)** assesses the necessity, proportionality, and risks of processing the attributes documented in the inventory, referencing specific code controls.
3. **[`responsible-ai.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/compliance/responsible-ai.md)** governs the algorithmic outputs (turnover risk scores, promotion predictions, and TreeSHAP waterfall explanations) with strict human-in-the-loop and non-causal usage requirements.
4. **[`legal-review-checklist.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/compliance/legal-review-checklist.md)** identifies the jurisdictional questions licensed legal counsel must evaluate before platform deployment.
5. **[`incident-response.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/compliance/incident-response.md)** provides immediate operational containment procedures for detected security events or personal data breaches.
6. **[`subprocessors.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/compliance/subprocessors.md)** tracks external cloud vendors and ensures compliance with data localization and DPA requirements.

---

## 3. Mandatory Review Triggers (Change Management)

These documents must **NOT** remain static. Engineering and product teams must trigger a formal compliance re-review whenever any of the following events occur:

| Change Event | Impacted Documents | Required Action |
|---|---|---|
| **Database Schema Change** (new column or table in Alembic migration) | `data-inventory.md`, `dpia-lite.md` | Add field to inventory table; verify retention and erasure cascade paths; run `scripts/audit/docs_vs_code_check.py`. |
| **New Model Training / Release** (new model weights or features) | `responsible-ai.md`, `dpia-lite.md` | Update model card performance metrics, fairness parity ratios, and disparate impact audits with empirical test outputs. |
| **New Third-Party Vendor** (adding package to `requirements.txt` or `package.json`) | `subprocessors.md`, `legal-review-checklist.md` | Audit data touched; execute DPA; confirm hosting region; update CSP header in `app/middleware/security.py`. |
| **New API Feature / Router** (new endpoint or export format) | `dpia-lite.md`, `data-inventory.md`, `legal-review-checklist.md` | Verify role-based access control (Admin vs. Viewer), audit logging, and suppression threshold enforcement. |
| **Jurisdictional Expansion** (deploying in a new country or territory) | `legal-review-checklist.md`, `subprocessors.md` | Engage local legal counsel to evaluate domestic labor and data privacy laws (e.g. India DPDP Act, GDPR, EEOC). |

---

## 4. Master Registry of `[PLACEHOLDER]` Tags Requiring Human Completion

To finalize these documents for production deployment, designated human owners must complete the following items:

| Document | Placeholder Tag | Description & Required Input | Suggested Human Owner |
|---|---|---|---|
| **`data-inventory.md`** | `[PLACEHOLDER: Institution Legal Entity Name]` | Legal business name of the deploying tenant entity. | Institutional Legal Counsel |
| **`data-inventory.md`** | `[PLACEHOLDER: DPO Contact Email]` | Official contact email address for privacy inquiries. | Data Protection Officer |
| **`dpia-lite.md`** | `[PLACEHOLDER: Lead Assessor / Privacy Engineer Name]` | Name of privacy engineer conducting technical assessment. | Lead Security Engineer |
| **`dpia-lite.md`** | `[PLACEHOLDER: Data Protection Officer / Legal Counsel Name]` | Formal DPO reviewer. | Data Protection Officer |
| **`dpia-lite.md`** | `[PLACEHOLDER: Signing Executive Name / Title]` | Executive accountable for residual risk acceptance. | CISO / Chief People Officer |
| **`responsible-ai.md`** | `[PLACEHOLDER: Name / Role]` | Lead owner for algorithmic fairness and model monitoring. | ML Engineering Lead / HR VP |
| **`responsible-ai.md`** | `[PLACEHOLDER: Contact / Committee]` | AI ethics or compliance review board contact. | AI Ethics Committee |
| **`legal-review-checklist.md`** | `[PLACEHOLDER: Legal Counsel Name / Firm]` | External or in-house law firm conducting regulatory review. | General Counsel |
| **`legal-review-checklist.md`** | `[PLACEHOLDER: Legal Counsel Findings]` (12 items) | Written legal determination for lawful basis, labor rules, and profiling. | Licensed Legal Counsel |
| **`incident-response.md`** | `[PLACEHOLDER: Security Incident Lead]` | Assigned Incident Commander for security escalations. | Head of Information Security |
| **`incident-response.md`** | `[CONFIRM WITH LEGAL: ...]` | Statutory notification deadline hours confirmed per jurisdiction. | Licensed Legal Counsel |
| **`subprocessors.md`** | `[PLACEHOLDER: Cloud Provider / Region]` | Exact AWS/GCP/Azure region where PostgreSQL and Redis are hosted. | DevOps / Cloud Architect |
| **`subprocessors.md`** | `[PLACEHOLDER: Contract status not reviewed / DPA required]` | Status of signed Data Processing Agreements with vendors. | Procurement / Legal |

