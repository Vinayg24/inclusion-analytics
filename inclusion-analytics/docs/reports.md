# Inclusion Analytics Platform — Executive Inclusion Report Architecture

This document describes the design, privacy invariants, accessibility standards, scheduling mechanics, and limitations of the on-demand and scheduled **Inclusion Report** generator (`/reports`).

---

## 1. Purpose & Privacy Invariants

The Inclusion Report provides institutional administrators with board-ready PDF and Word (`.docx`) briefings summarizing aggregate workforce equity indicators without exposing individual-level data or small demographic cells.

### Zero Individual Data Rule
- The report builder strictly calls the platform's aggregate service layer (`metrics_query_service`, `decomposition_service`, `benchmark_service`, `alert_service`).
- Raw employee identifiers (`employee_id`), individual salaries, names, and individual-level ML risk scores/SHAP explanations are **never queried, cached, or serialized** into report artifacts.

### Small-Cell Suppression ($k < 5$)
- All demographic cells with headcount $< 5$ (alongside complementary secondary suppressed cells) are excluded from metric tables, narrative insights, and chart bars.
- In the **Data Protection** section, the report discloses **how many** cells/subgroups were hidden (e.g., `"4 demographic subgroups suppressed to protect privacy"`), **never which** groups, departments, or exact headcounts were hidden.

---

## 2. Report Content Structure

Administrators can toggle individual sections prior to generation:

1. **Cover Block** (Always Included): Institution name, reporting period label, dataset snapshot date, generation timestamp, and explicit **Data Provenance** (`synthetic_demo`, `institution_real`, `public_survey`, plus dataset source licence & attribution when applicable).
2. **Executive Summary** (`executive_summary`): Plain-language narrative synthesis highlighting key aggregate observations and uncertainty context.
3. **Core Equity KPIs** (`kpis`): The four institutional indicators (Representation Ratio, Promotion Rate Disparity, Unadjusted Median Pay Gap, Annualized Voluntary Attrition) paired with 95% bootstrap confidence intervals and explicit statistical distinction statements (*"clearly different"* vs. *"not clearly different"* vs. *"insufficient data"*).
4. **Accessible Visual Charts** (`charts`): Matplotlib PNG visualizations rendered in the platform's **Okabe-Ito colour-blind-safe palette** (`#07518A`, `#E69F00`, `#009E73`, `#CC79A7`, `#56B4E9`, `#D55E00`) with dark borders (`#1B2A3A`), diagonal/dot/cross hatch patterns, direct data labels, and embedded descriptive alt text.
5. **Pay-Gap Decomposition** (`decomposition`, shown when salary and sufficient covariates are available): Twofold Oaxaca-Blinder breakdown (reference coefficients) showing Explained vs. Unexplained components, 95% CIs, factor group contributions, and explicit caveat (*"Unexplained does not mean discrimination..."*).
6. **UK Gender Pay Gap Reference Benchmark** (`benchmarks`, shown when UK GPG reference rows are seeded): Institutional percentile positioning (`p10`–`p90`), national employer count ($N \ge 30$), Open Government Licence attribution, and structural comparability disclosures.
7. **Alert Summary** (`alerts`): Aggregate active alert totals by severity (`action`, `watch`, `info`) and lifecycle status (`open`, `acknowledged`, `resolved`), filtering out any suppressed cohorts.
8. **Data Protection Summary** (`data_protection`): Count of hidden subgroups ($k < 5$), complementary suppression policy, and privacy guarantees without disclosing suppressed identities.
9. **Methodology Appendix** (`methodology`): Concise mathematical definitions for all 4 KPIs, percentile bootstrap CI estimation, Benjamini-Hochberg False Discovery Rate control, and algorithmic fairness/ML scope notes.
10. **Limitations & Decision-Support Disclaimer** (`limitations`): Correlation vs. causation warning, small-sample statistical power constraints, and the mandatory platform disclaimer: *"A decision-support tool, not a decision."*

---

## 3. Accessibility Standards (PDF & DOCX)

Both deliverable formats adhere to institutional document accessibility practices:
- **Document Metadata**: Title, Subject, Author, and language metadata (`en-US` in PDF Catalog `/Lang` and DOCX `core_properties.language` + `w:lang`) are populated on every output.
- **Heading Hierarchy**:
  - **PDF**: Semantic HTML `<h1>`, `<h2>`, `<h3>` rendered via PyMuPDF Story paired with PDF document outline/bookmarks (`TOC`).
  - **DOCX**: Native Word `Heading 1`, `Heading 2`, `Heading 3` structural styles for screen-reader navigation.
- **Alt Text**: Every chart embeds descriptive `alt` text (`<img alt="...">` in PDF source HTML, `wp:docPr[@descr]` XML attribute in DOCX) alongside visible figure captions.
- **Table Semantics**: Clean `<thead>` / `<th scope="col">` structures in PDF and `w:tblHeader` repeating table headers in DOCX.
- **WCAG AA Color Contrast**: Deep Slate text (`#1B2A3A`) on Cream (`#FFF0D5`) / Surface (`#FFFBF2`) / White (`#FFFFFF`), and Cream text (`#FFF0D5`) on Deep Blue headers (`#07518A`).

---

## 4. Background Jobs, Signed Downloads, Retention & Scheduling

### Background Job Lifecycle
- `POST /reports` immediately persists an `InclusionReport` database record (`status = "queued"`), records an audit event, and schedules background compilation (`queued` $\rightarrow$ `running` $\rightarrow$ `succeeded` | `failed`).
- Failures record a sanitized `error_message` with sensitive tokens scrubbed so the UI and `/reports/{id}` can surface actionable diagnostics cleanly.

### Expiring Signed Download Links & Tenant Isolation
- `GET /reports/{id}/download` enforces **defense-in-depth**:
  1. Valid `admin` JWT bearer token (`require_admin`).
  2. Strict tenant ownership check (`report.tenant_id == admin_user.tenant_id`).
  3. HMAC-SHA256 signature verification over `"{report_id}:{tenant_id}:{format}:{expires}"` using `settings.secret_key`.
  4. Link expiration check (`expires >= now`, default 15-minute TTL).

### Retention Matching Tenant Settings
- Report expiration (`expires_at`) honors `Tenant.settings["data_retention_months"]` (default `12` months).
- Expired reports are automatically excluded from history listings and purged from disk/storage during retention maintenance.

### Optional Monthly Schedule (Cron-Style, Idempotent)
- Administrators can enable an optional monthly schedule (`day_of_month` 1–28, `hour_utc` 0–23) via `PUT /reports/schedule`.
- An APScheduler background job evaluates due schedules and assigns an idempotency key `monthly:{tenant_id}:{YYYY-MM}` enforced at the database level so duplicate triggers in the same calendar month never generate duplicate scheduled reports.
