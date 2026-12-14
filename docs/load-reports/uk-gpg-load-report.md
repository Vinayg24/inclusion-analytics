# UK Government Gender Pay Gap Reference Ingestion Report

- **Timestamp**: `2026-11-23T02:24:52.353914`
- **Source**: UK Government Gender Pay Gap Service (`gender-pay-gap.service.gov.uk`)
- **Licence**: Open Government Licence v3.0 (OGL v3.0)
- **Attribution**: *Contains public sector information licensed under the Open Government Licence v3.0.*
- **Total Raw Rows Processed**: 94,207
- **Total Validated Reference Records**: 94,203
- **Duplicate Submissions Filtered**: 4
- **Invalid Rows Excluded**: 0

## 1. Reporting Year Breakdown

| Reporting Year | Downloaded Rows | Valid Records Inserted | Duplicates | Invalid / No Gap |
| :--- | :--- | :--- | :--- | :--- |
| 2017 | 10,569 | 10,569 | 0 | 0 |
| 2018 | 10,838 | 10,838 | 0 | 0 |
| 2019 | 7,055 | 7,054 | 1 | 0 |
| 2020 | 10,583 | 10,580 | 3 | 0 |
| 2021 | 10,567 | 10,567 | 0 | 0 |
| 2022 | 10,908 | 10,908 | 0 | 0 |
| 2023 | 11,169 | 11,169 | 0 | 0 |
| 2024 | 11,315 | 11,315 | 0 | 0 |
| 2025 | 11,203 | 11,203 | 0 | 0 |

## 2. Sector Distribution (Top 10)

| Standard Industrial Classification (SIC) Section | Records |
| :--- | :--- |
| C - Manufacturing | 11,730 |
| P - Education | 10,827 |
| N - Administrative and support service activities | 10,236 |
| G - Wholesale and retail trade | 8,301 |
| Q - Human health and social work activities | 8,076 |
| Unknown / Unspecified | 7,619 |
| M - Professional, scientific and technical activities | 6,424 |
| J - Information and communication | 4,581 |
| I - Accommodation and food service activities | 4,580 |
| O - Public administration and defence | 4,248 |

## 3. Employer Size Band Distribution

| Employer Size Band | Records |
| :--- | :--- |
| 250 to 499 | 41,066 |
| 500 to 999 | 23,450 |
| 1000 to 4999 | 20,166 |
| 5000 to 19,999 | 4,395 |
| Less than 250 | 3,774 |
| Unknown | 786 |
| 20,000 or more | 566 |

## 4. Privacy & Data Minimisation Audit

- [x] **No Employer Names**: All identifying attributes (`EmployerName`, `EmployerId`, `Address`, `PostCode`, `CompanyNumber`, `ResponsiblePerson`) stripped during streaming ingestion.
- [x] **No Cross-Tenant Contamination**: Reference table has no `tenant_id`; read-only access granted to all tenants.
- [x] **Deduplication**: Multi-filing employers within the same year deduplicated by unique ID.
- [x] **Sector Resolution**: Multi-valued SIC codes resolved deterministically via primary activity.