# Explainable Inclusion Analytics Platform — Examiner Viva Q&A Guide

> **Document Type**: Comprehensive Viva / Examination Defense Q&A  
> **Applies to Version**: v1.0.0  
> **Target Audience**: Student Team, Faculty Supervisors, External Technical Examiners  
> **Rule of Answering**: Grounded, concise, technically rigorous, and honest. Never invent features or claim certifications that do not exist in code.

---

## Category 1: Data, Privacy & Disclosure Control

### Q1: Is the employee data used in this project real or synthetic?
**Answer**:
The platform comes pre-seeded with **1,500 synthetic employee records** generated using parameterized distributions that mirror typical university faculty and staff hierarchies. We do not use real individual records in the demo environment to eliminate any risk of real-world data breaches. However, the ingestion engine and schema are built to process standard real HRIS exports (.csv and .xlsx) with full row-level schema validation.

### Q2: How exactly does the system prevent re-identification in small cohorts?
**Answer**:
We apply two-stage Statistical Disclosure Control:
1. **Primary Suppression**: Any cell with a headcount of $k < 5$ is masked (`headcount: null`, `suppressed: true`).
2. **Complementary (Secondary) Suppression**: If a row or column marginal total is known, masking only one cell allows an adversary to deduce the hidden number by subtraction ($Total - \sum Known = Hidden$). Our algorithm identifies and suppresses the second-smallest cell in the marginal group, mathematically preventing algebraic reconstruction.

### Q3: Why did you choose $k < 5$ instead of $k < 3$ or $k < 10$?
**Answer**:
The threshold $k = 5$ represents the established standard across institutional research and statutory statistics bodies (such as the UK Higher Education Statistics Agency [HESA] and the US National Center for Education Statistics [NCES]). A threshold of $k = 3$ is too susceptible to re-identification via background knowledge, while $k = 10$ would over-suppress legitimate academic departments, rendering dashboards uninformative.

### Q4: Does suppression also apply to alerts and ML explanations?
**Answer**:
Yes. Alerts evaluating groups smaller than 5 individuals are automatically suppressed from the UI and audit logs (`alert_service.py`). For ML fairness audits, intersectional demographic cells with fewer than 30 individuals are marked `insufficient_data: True` to prevent statistical instability.

### Q5: How does the system handle an employee's request for data deletion or correction under DPDP/GDPR?
**Answer**:
Under the `/privacy` API router, administrators can trigger targeted erasure or rectification:
- Individual employee records can be purged via `DELETE /privacy/employees/{employee_ref}`, which cascades across employee tables, ML predictions, and cached metrics.
- Complete institutional tenant data can be scheduled for purge via `POST /privacy/institution/request-deletion` with a 30-day grace period.

### Q6: Can administrators disable privacy suppression to view raw numbers?
**Answer**:
No. Primary and complementary suppression is enforced at the service calculation layer (`suppression_service.py`) before payloads reach the API serialization layer. Neither Admin nor Viewer roles can bypass cell suppression.

---

## Category 2: Machine Learning & Feature Engineering

### Q7: Why did you choose XGBoost over a Deep Neural Network or Logistic Regression?
**Answer**:
Tabular HRIS datasets typically exhibit non-linear feature interactions, mixed numerical and categorical types, and moderate sample sizes ($N = 1,000 \text{ to } 50,000$). XGBoost consistently outperforms deep neural networks on tabular benchmarks while maintaining exact compatibility with polynomial-time TreeSHAP algorithms. Logistic regression was evaluated as a baseline but failed to capture non-linear tenure and salary compression interactions.

### Q8: Why did you completely exclude gender and ethnicity as training features?
**Answer**:
Under Title VII of the Civil Rights Act of 1964 and modern algorithmic fairness guidelines, using protected characteristics as predictive inputs in employment decisions creates direct disparate treatment liability. By quarantining demographic variables entirely from the training pipeline, we ensure that models predict solely on operational factors (`job_level`, `tenure`, `salary`, `salary_vs_job_level_median`, `time_since_hire`).

### Q9: Could operational features like salary act as hidden proxies for protected attributes?
**Answer**:
Yes, this is an inherent challenge in workforce data. In our mutual information audit (`docs/model-card.md`), `salary` shared an empirical mutual information of $0.0512$ with `gender` due to historical market imbalances. However, removing `salary` completely collapsed predictive PR-AUC from $0.2860$ to $0.1412$. We retain `salary` but enforce continuous Fairlearn disparity auditing to monitor demographic parity drift on every new dataset ingestion.

### Q10: What are the target variables for your models?
**Answer**:
We train two separate platform models:
1. `attrition_platform_v1.0.0.joblib`: Target is `attrited_flag` (Binary: 1 = employee separated/left, 0 = active).
2. `promotion_platform_v1.0.0.joblib`: Target is `promoted_flag` (Binary: 1 = promoted in snapshot period, 0 = not promoted).

### Q11: How do you handle class imbalance in turnover prediction?
**Answer**:
In our dataset, annual turnover is approximately 16.5% (base rate). We evaluate models using Precision-Recall AUC (PR-AUC = 0.2860) and Brier Calibration Scores (0.1284) rather than raw accuracy, which is misleading under imbalance. Hyperparameter tuning uses `scale_pos_weight` and stratified 5-fold cross-validation.

### Q12: How often are models retrained?
**Answer**:
Models are currently versioned artifacts (`v1.0.0`) packaged within the application. Batch rescoring executes automatically upon new dataset uploads via background tasks. Retraining occurs out-of-band when drift monitoring detects that the demographic parity ratio drops below 0.80 or data distribution divergence occurs.

---

## Category 3: Explainable AI & TreeSHAP

### Q13: Why did you use TreeSHAP instead of LIME or feature permutation importance?
**Answer**:
Permutation importance only provides global population averages, failing to explain individual employee predictions. LIME provides local explanations but relies on random perturbation sampling, leading to inconsistent explanations across runs. `shap.TreeExplainer` calculates mathematically exact Shapley values in polynomial time ($O(TLD^2)$), satisfying efficiency, symmetry, and additivity axioms.

### Q14: How is TreeSHAP visualized in the frontend?
**Answer**:
We render an interactive Waterfall Chart component (`ShapWaterfall.tsx`). It begins at the institutional base rate ($E[f(x)] = 16.5\%$) and displays each feature's positive (risk-increasing, red) or negative (risk-decreasing, green) contribution bars, summing exactly to the final prediction log-odds.

### Q15: Why do your explanations emphasize "association" rather than "causation"?
**Answer**:
Observational machine learning models identify statistical correlations, not counterfactual causation. Stating that "low salary caused turnover" would be technically false and legally reckless in an HR setting. Our explanation templates strictly output associative language (e.g., *"Lower salary relative to job-level median is associated with higher turnover probability"*), accompanied by a mandatory statutory disclaimer.

### Q16: What happens if an employee has zero tenure or missing salary?
**Answer**:
Our preprocessing pipeline (`ml/src/preprocess.py`) imputes missing numerical values using median strategy within job level and categorizes missing departments as `"Unknown"`. If data violates mandatory schema requirements, the ingestion validator rejects the row during initial file parsing.

---

## Category 4: Algorithmic Fairness & Legal Boundaries

### Q17: Is your model certified "bias-free"?
**Answer**:
No, and no machine learning model can ever be mathematically proven completely "bias-free". We follow strict engineering honesty: we measure and report disparity metrics openly. In our audit, the gender parity ratio is 0.9025 (PASS), but ethnicity parity in promotion is 0.7694, which the platform transparently flags for administrative review.

### Q18: Why don't you use different decision thresholds for different demographic groups to equalize outcomes?
**Answer**:
Because doing so in employment-related decisions is **illegal under Title VII of the Civil Rights Act of 1964** (42 U.S.C. § 2000e-2(l)) and the US Supreme Court precedent in *Ricci v. DeStefano*, which prohibits using different cutoff scores on the basis of race, color, religion, sex, or national origin. We enforce a uniform, calibrated decision threshold ($0.50$).

### Q19: What fairness metrics do you calculate?
**Answer**:
Using the Fairlearn library, we compute:
1. **Demographic Parity Ratio**: Selection rate of the least favored group divided by the selection rate of the most favored group.
2. **Demographic Parity Difference**: Absolute difference in selection rates across cohorts.
3. **Equal Opportunity Difference**: Difference in True Positive Rates (TPR) across demographic groups.

### Q20: How does your platform adhere to the EEOC Four-Fifths Rule?
**Answer**:
The platform evaluates the selection rate ratio $\frac{\text{Rate}_{min}}{\text{Rate}_{max}}$. If the ratio falls below 0.80 (four-fifths), the Alert Engine triggers an automated **Fairness Drift Alert** flagged in amber, requiring administrative investigation.

### Q21: What is the "human-in-the-loop" requirement in your system?
**Answer**:
The platform is strictly an assistive decision-support tool. It contains no automated webhooks or capabilities to initiate terminations, salary adjustments, or promotion actions. All recommendations require human review, investigation, and recorded notes before an alert can transition to `Resolved`.

---

## Category 5: Architecture, Backend & Database

### Q22: Why did you choose FastAPI over Django or Flask?
**Answer**:
FastAPI offers native asynchronous ASGI execution (`async/await`), automatic OpenAPI 3.1 documentation generation, and high-speed data validation via Pydantic V2. In our load tests, FastAPI handled 355 req/s with sub-300ms p95 latencies, significantly outperforming synchronous WSGI frameworks under concurrent load.

### Q23: How do you guarantee multi-tenant data isolation?
**Answer**:
Every domain model (`Employee`, `Dataset`, `Metric`, `Alert`, `User`) carries an indexed `tenant_id` foreign key. All SQL queries execute through tenant-scoped session filters derived from cryptographically verified JWT tokens. Cross-tenant access is tested and blocked at both the middleware and router levels (verified by 17 passing isolation tests).

### Q24: What database design choices were made for scalability?
**Answer**:
We use PostgreSQL 16 with:
- Composite indexing on `(tenant_id, department)` and `(tenant_id, dataset_id)`.
- Immutable append-only logging for `audit_log` with trigger-level deletion blocks.
- 19 normalized relational tables managed through 7 sequential Alembic migrations.

### Q25: How does Redis caching work, and what happens if Redis crashes?
**Answer**:
Redis caches aggregated demographic summaries and heatmap queries under composite keys (`tenant:{id}:dataset:{id}:heatmap`). If Redis becomes unavailable, our circuit breaker and cache manager fall back gracefully to in-memory caching and direct PostgreSQL execution without throwing 500 errors (verified in Chaos Scenario 1).

---

## Category 6: Security, Authentication & Observability

### Q26: How does your authentication mechanism prevent session hijacking?
**Answer**:
We implement dual-token authentication:
- Short-lived Access Tokens: 15-minute expiration, signed with HS256.
- Refresh Tokens: Stored as SHA-256 hashes with session family IDs. Presenting an already-revoked refresh token immediately triggers token reuse detection, revoking the entire session family across all devices.

### Q27: How does your PII log scrubber work?
**Answer**:
Our custom logging formatter (`app/core/log_scrubber.py`) intercepts log records before emission to stdout, files, or Sentry. Using compiled regular expressions, it redacts Bearer tokens, JWTs, passwords, emails, Social Security numbers, and exact compensation figures, replacing them with markers like `[REDACTED_TOKEN]` and `[REDACTED_EMAIL]`.

### Q28: How is the system monitored in production?
**Answer**:
1. **Metrics**: Internal Prometheus exposition endpoint (`GET /metrics`) tracking HTTP request rates, latencies, background job queue depths, and circuit breaker states.
2. **Health Checks**: `/health` (liveness) and `/ready` (readiness: DB, Redis, ML component, migrations).
3. **Tracing**: Distributed `X-Request-ID` propagation across frontend, backend, and background jobs.

---

## Category 7: Deployment, Real-World Adoption & Limitations

### Q29: How would a real university deploy this platform?
**Answer**:
We document two validated deployment paths:
- **Managed PaaS (Path A)**: Frontend on Vercel; Backend, PostgreSQL, and Redis on Render or Railway using our blueprint manifests (`render.yaml` and `railway.json`).
- **Single-VM / On-Premise (Path B)**: Docker Compose (`docker-compose.prod.yml`) with automated HTTPS via Caddy, pinned multi-stage Dockerfiles, and non-root Linux service users (`appuser:10001`).

### Q30: What are the primary technical limitations of this system today?
**Answer**:
We honestly acknowledge three engineering limitations:
1. **Historical Pattern Replication**: If past university promotion practices were historically skewed, models will reflect those patterns until deliberate institutional interventions occur.
2. **Data Minimums**: ML calibration requires at least 200 employee records to generate reliable probability distributions.
3. **Small-Cell Information Loss**: In departments with fewer than 10 total staff, complementary suppression masks substantial portions of the demographic heatmap to guarantee privacy.

