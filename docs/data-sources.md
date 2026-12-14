# Public Data Sources & Legal Provenance Register

> **Status**: DRAFT - needs human and legal review  
> **Last reviewed**: 2026-11-23  
> **Applies to version**: 1.0.0  
> **License Compliance Mode**: Open Database License (ODbL) 1.0 & Database Contents License (DbCL) 1.0  

This document specifies the exact technical, legal, and operational provenance for public datasets integrated into the Explainable Inclusion Analytics Platform.

---

## 1. Stack Overflow Annual Developer Survey

The platform integrates public benchmark data from the official Stack Overflow Annual Developer Survey to allow institutions to benchmark representation and compensation parity against broader industry developer populations.

### A. Legal & Licensing Register
- **Dataset Title**: Stack Overflow Annual Developer Survey
- **Dataset Edition / Year**: 2026 (Historical Archive: 2011–2026)
- **Publisher / Rights Holder**: Stack Exchange Inc.
- **Official Repository**: [github.com/StackExchange/Survey](https://github.com/StackExchange/Survey)
- **Official Portal**: [survey.stackoverflow.co](https://survey.stackoverflow.co)
- **Primary Data License**: **Open Database License (ODbL) v1.0**
  - *Full License Text*: [opendatacommons.org/licenses/odbl/1-0](https://opendatacommons.org/licenses/odbl/1-0/)
  - *Summary of Terms*: Free to share, create, and adapt the database, provided that Stack Exchange Inc. is attributed, any adapted database is shared under the ODbL, and redistributed versions remain open.
- **Individual Contents License**: **Database Contents License (DbCL) v1.0**
  - *Full License Text*: [opendatacommons.org/licenses/dbcl/1-0](https://opendatacommons.org/licenses/dbcl/1-0/)
- **Statutory Attribution Notice**:
  > *"Data is published under the Open Database License (ODbL) 1.0; individual cell contents are published under the Database Contents License (DbCL) 1.0. Data source: Stack Exchange Inc. (survey.stackoverflow.co)."*
- **Retrieval Date**: 2026-11-23
- **Archive Checksum (Git LFS SHA-256)**: `ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c`

---

## 2. Ingestion & Transformation Methodology

Public benchmark survey responses differ fundamentally from internal institutional enterprise HR records. To ingest survey data safely without leaking raw respondent identifiers or making invalid causal assumptions, the platform executes strict deterministic transformations via `app/adapters/stackoverflow.py`.

### A. Real Column Mappings

Based on empirical inspection of the official archive schema (`survey_results_schema.csv`) and public results (`survey_results_public.csv`):

| Platform Schema Field | Raw Survey Column | Survey Question Text | Transformation & Cleaning Logic |
| :--- | :--- | :--- | :--- |
| `employee_id` | `ResponseId` | Integer Survey ID (`1`, `2`, ...) | **Pseudonymous salted SHA-256 hash**: `SO-` + `sha256(salt + ResponseId)[:12]`. Raw survey IDs are never stored bare. Salt is managed via `SURVEY_PSEUDONYMIZATION_SALT`. |
| `department` | `Role` | *"Which of the following best describes your current role...?"* | Cleaned into canonical platform departments: Full-stack/Back-end/Front-end -> `Software Engineering`; Data Science/ML -> `Data & AI`; DevOps/SRE/Cloud -> `Platform & Infrastructure`; Security -> `Cybersecurity`; Mgmt -> `Management & Leadership`; unmapped -> `Other Engineering`. |
| `job_level` | `WorkExp` | *"How many years have you been working professionally in total?"* | Mapped to career stages: 0–2 yrs -> `Junior`; 3–5 yrs -> `Mid-Level`; 6–10 yrs -> `Senior`; 11–15 yrs -> `Lead / Staff`; 16+ yrs -> `Principal / Executive`. |
| `tenure` | `WorkExp` | Professional work experience | Stored as float years of professional experience (labeled *"Experience"* in the UI). |
| `salary` | `ConvertedCompYearly` | *"Annual compensation converted to USD..."* | Filtered for positive values (> $0). Outliers below \$15,000 (minimum wage floor) or above \$1,000,000 are excluded. Salaries are winsorized at the 1st and 99th percentiles. |
| `gender` | `Gender` | *"Which of the following best represents your gender identity?"* | Mapped: `"Man"` -> `Male`; `"Woman"` -> `Female`; multi-selects (e.g. `"Man;Non-binary"`) or non-binary -> `Multiple / self-described`; missing/declined -> `Prefer not to say`. |
| `ethnicity` | N/A | *Not surveyed in recent Stack Overflow releases* | Stored as `Not reported / Public Survey`. Intersectional metrics isolate gender-level distributions. |
| `promoted_flag` | N/A | *No longitudinal promotion events in cross-sectional survey* | Set strictly to `None`. |
| `attrited_flag` | N/A | *No departure events in survey responses* | Set strictly to `None`. |
| `hire_date` | N/A | *No institutional appointment dates* | Set strictly to `None`. |

### B. Country Filtering Rationale
Compensation and purchasing power parity vary radically across geographic markets. Ingesting global responses into a single compensation pool would create artificial pay disparities driven purely by macroeconomic exchange rates rather than institutional inclusion.
- **Default Filter**: `Country == "United States of America"` (largest homogeneous sample with direct USD compensation parity).
- **Alternative Cohorts**: The CLI loader (`scripts/load_stackoverflow.py --country "<COUNTRY>"`) allows ingesting alternative sovereign samples (e.g. United Kingdom, Germany, Canada) into distinct benchmark datasets.

### C. Winsorization & Outlier Bounds
To prevent volunteer reporting jokes (e.g. \$1,000,000,000 salaries) or non-substantive entries (\$1/year) from skewing median pay gaps:
- Pre-filtering: Salaries < \$15,000 or > \$1,000,000 are logged and excluded.
- Winsorization: Values below the 1st percentile are clamped to the 1st percentile; values above the 99th percentile are clamped to the 99th percentile.
- Cleaning counters record: `raw_total`, `country_matched`, `excluded_missing_salary`, `excluded_salary_bounds`, `winsorized_count`, and `final_cleaned`.

---

## 3. Capability Gating & Feature Disablement

Because cross-sectional public survey data lacks longitudinal event history, the platform strictly disables inapplicable features:

| Feature / Metric | Public Survey Dataset Status | Technical Enforcement | Rationale |
| :--- | :--- | :--- | :--- |
| **Representation Ratio** | **ENABLED** | `can_calculate_representation: true` | Demographic representation across role families and career bands is valid. |
| **Pay Gap Calculation** | **ENABLED** | `can_calculate_pay_gap: true` | Median compensation ratios within job levels are mathematically valid. |
| **Promotion Gap** | **DISABLED** | `can_calculate_promotion: false` | Survey captures a single point in time. No promotion events exist. Returns `missing_promoted_flag`. |
| **Attrition Rate** | **DISABLED** | `can_calculate_attrition: false` | All survey respondents are active survey takers; no departure events exist. |
| **ML Predictive Risk Scoring** | **DISABLED** | `can_run_ml: false` | Automated attrition scoring on public survey respondents violates statistical grounding and AI ethics. Rejected with HTTP 422. |
| **Individual SHAP Waterfall** | **DISABLED** | `can_run_ml: false` | Individual explanation endpoints reject public benchmark records to prevent non-contextual decision-making. |

---

## 4. Tenant Isolation: "Public Data Lab"

Public benchmark data is never mingled with private institutional HR datasets:
- Provisioned inside a dedicated read-only tenant: **Public Data Lab** (`domain: public-data.local`).
- Row-level database partitioning ensures institutional tenant members cannot view or alter public survey rows as their own employees.
- Public benchmark metrics serve purely as external reference points alongside institutional figures.

---

## 5. UK Government Gender Pay Gap Service (Statutory Reference Benchmarking)

The platform integrates statutory public reference data published under UK mandatory gender pay gap reporting regulations (Equality Act 2010 (Gender Pay Gap Information) Regulations 2017) to allow employers to contextualize their internal pay gap against national and sector-wide reference distributions.

### A. Legal & Licensing Register
- **Dataset Title**: UK Gender Pay Gap Reporting Data
- **Publisher / Rights Holder**: UK Government / Government Equalities Office (GEO) & Cabinet Office
- **Official Download Portal**: [gender-pay-gap.service.gov.uk/viewing/download-data/{year}](https://gender-pay-gap.service.gov.uk)
- **Primary Data License**: **Open Government Licence v3.0 (OGL v3.0)**
  - *Full License Text*: [nationalarchives.gov.uk/doc/open-government-licence/version/3/](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)
  - *Statutory Attribution Requirement*:
    > *"Contains public sector information licensed under the Open Government Licence v3.0."*
- **Retrieval Date**: 2026-11-23
- **Coverage**: Reporting years 2017 through 2025 inclusive (9 complete reporting cycles, 94,203 verified employer records).

### B. Privacy-by-Design & Data Minimisation
In accordance with differential privacy and statutory data minimisation principles:
- **No Employer Identifiers Stored**: The ingestion pipeline (`scripts/load_uk_gpg.py`) strips all company names (`EmployerName`), company IDs (`EmployerId`), company registration numbers (`CompanyNumber`), and physical addresses (`Address`, `PostCode`).
- **Global Reference Store**: Data is stored in a global non-tenant reference table (`uk_gpg_benchmarks`) with no `tenant_id`. The application database role possesses read-only access.
- **Small-Cohort Privacy Floor**: If any demographic cohort (by sector or employer size) contains fewer than 30 reporting organizations, percentiles are completely suppressed (`status: "insufficient_data"`).

### C. Statutory Formula & Metric Comparability
- **UK Statutory Formula**: `gap_percent = ((men_hourly_rate - women_hourly_rate) / men_hourly_rate) * 100.0`. Positive indicates men earn more than women; negative indicates women earn more.
- **Comparability Boundaries**: The UK benchmark uses statutory gross hourly pay snapshots for UK organizations with 250+ employees; the platform's internal pay gap is calculated on annual base salaries of the uploaded cohort. These figures are directional reference points and must not be used as substitutes for statutory equal pay audits.
