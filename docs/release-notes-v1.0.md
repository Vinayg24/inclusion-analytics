# Inclusion Analytics Platform — Release Notes v1.0.0

> **Release Version**: `v1.0.0` (API `v0.1.0`)  
> **Release Date**: November 23, 2026  
> **Status**: Production-Ready Academic Evaluation Release  
> **Tag**: `v1.0.0`

---

## 1. What's Included in v1.0.0

### Core Capabilities
* **Multi-Tenant Foundation**: Full institutional data isolation across 19 relational tables with row-level foreign key constraints.
* **Privacy-by-Design Aggregation**: Mathematical Primary ($k < 5$) and Complementary Statistical Cell Suppression preventing identity deduction in small academic departments.
* **Explainable Machine Learning**: Gradient-boosted decision tree pipelines (`XGBoostClassifier` 3.4.1) for Attrition Risk and Promotion Likelihood, explained via polynomial-time `TreeSHAP` local waterfall attributions.
* **Feature Quarantine**: Demographic attributes (`gender`, `ethnicity`) are strictly quarantined from all model training and inference matrices.
* **Algorithmic Fairness Audits**: Automated Fairlearn disparity auditing across demographic parity ratios and equal opportunity true positive rate gaps.
* **Continuous Alert Engine**: 7 automated equity rules evaluating promotion velocity disparities, unadjusted pay gaps, low representation, and attrition spikes, backed by a state-machine lifecycle (Open -> Acknowledged -> Resolved).
* **Role-Based Access Control**: Strict privilege separation between `Admin` and `Viewer` roles (pay gap figures and upload controls are masked from viewers).
* **Defense-in-Depth Security**: JWT authentication (15-min access / 7-day rotated refresh tokens), bcrypt password hashing, PII/credential log scrubber, and strict Content Security Policy.
* **One-Command Demo Reset**: Automated seed script (`scripts/reset_demo.py`) that provisions pristine demo tenants and 1,500 synthetic employee records in under 10 seconds.

---

## 2. Empirical Verification Highlights

* **Automated Test Suite**: **108 passed**, 0 failed (`pytest` in 33.37s).
* **Audit Proofs**: 100% pass across privacy, RBAC, security, and mathematical verification suites.
* **Throughput**: **360,072 rows/second** ingestion throughput (50,000 records parsed in 0.139s).
* **Latency**: Uncached dashboard summary **289.23 ms** ($< 300\text{ ms}$ SLA); warm cache **33.10 ms** ($< 50\text{ ms}$ SLA).
* **Fault Tolerance**: 5/5 passed chaos scenarios (Redis partition, ML component outage, DB connection reset, disk full, payload flood).

---

## 3. Known Issues & Limitations

1. **Historical Data Reflection**: Predictions reflect patterns present in historical HRIS datasets; the model reflects historical institutional advancement rates until deliberate policy interventions occur.
2. **Minimum Calibration Cohort**: Reliable probability calibration requires an institutional snapshot of at least 200 employee records.
3. **Small-Cell Information Loss**: In departments with fewer than 10 total staff, complementary suppression will mask substantial portions of the demographic heatmap to guarantee privacy.
4. **Offline Local CDNs in Isolated Proxies**: While Cloudflare CDN handles Swagger UI globally, completely air-gapped environments without any intranet/internet access should utilize `/redoc` or direct JSON schema inspection (`/openapi.json`).

---

## 4. Demo-Data Disclosure & Privacy Notice

> [!IMPORTANT]
> **Synthetic Demo Data Notice**  
> All employee records, names, departments, salary figures, and demographic indicators present in the default seed database (`scripts/seed.py`) are **100% synthetic**. They were programmatically generated from randomized statistical distributions to simulate realistic higher-education workforce dynamics. No data from real, identified living persons is contained within this repository.

