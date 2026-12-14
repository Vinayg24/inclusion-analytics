# Contributing to Inclusion Analytics

Thank you for helping improve Inclusion Analytics! Please follow these engineering, privacy, and verification standards for every change.

## Development Setup

```powershell
# Backend (FastAPI + SQLite local demo)
cd inclusion-analytics/backend
pip install -r requirements.txt
alembic upgrade head
cd ../..
python scripts/reset_demo.py

# Frontend (Next.js 14)
cd inclusion-analytics/frontend
npm install
npm test -- --watchAll=false
```

## Non-Negotiable Engineering & Privacy Rules

1. **Zero Unsuppressed Cells:** Any aggregation, breakdown, simulation projection, export, PDF/DOCX report, or assistant tool output must enforce `k >= 5` primary suppression and complementary secondary suppression when totals could leak a small subgroup.
2. **Quarantine Protected Attributes in ML & Decomposition Covariates:** Never include `gender`, `ethnicity`, or proxy identifiers as training features for predictive risk models or as explanatory covariates in Oaxaca-Blinder pay decomposition.
3. **Preserve Strict Tenant & Role Isolation:** Extract `tenant_id` solely from validated JWT context—never request query parameters or bodies. Return `404` for cross-tenant resource lookups and `403` for unauthorized Admin actions by Viewers.
4. **Keep Claims Grounded & Honest:** Do not add regulatory certification claims, unverified numbers, or "zero-bias" marketing language. Run the overclaim scanner before pushing documentation changes.
5. **Security Hygiene:** Never store auth tokens in `localStorage`, never log raw employee identifiers alongside demographic attributes in audit records, and never commit API keys or secrets.

## Required Checks Before Opening a Pull Request

Run all verification suites locally:

```powershell
# Backend unit & privacy integration tests
cd inclusion-analytics/backend
pytest -q

# ML & TreeSHAP parity tests
cd ..\..
pytest ml/tests/ -q

# Frontend tests & WCAG 2.1 AA contrast check
cd inclusion-analytics\frontend
npm test -- --watchAll=false
npm run check-contrast

# Security, privacy, isolation, and overclaim audits
cd ..\..
python scripts/security/scan_secrets.py
python scripts/audit/overclaim_scan.py
python scripts/audit/audit_privacy.py
python scripts/audit/test_isolation_rbac.py
python scripts/audit/test_security_auth.py
python scripts/audit/verify_metrics_math.py
python scripts/audit/verify_api_contract_db.py
```

## Reporting Bugs & Requesting Features

Please use the templates in [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) when filing bug reports or feature proposals.
