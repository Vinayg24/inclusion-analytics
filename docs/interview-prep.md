# Technical & Recruiter Interview Preparation

> Concise, honest answers grounded strictly in verified project design, code behavior, and measured results.

---

## 1. 25 Likely Recruiter & Technical Questions

### Architecture & Product
1. **What problem does Inclusion Analytics solve in one sentence?**
   It helps HR and DE&I teams quantify representation, pay, promotion, and attrition gaps with statistical confidence intervals and privacy protection while surfacing systemic drivers instead of raw employee lists.
2. **Why build privacy suppression ($k < 5$) at the service layer instead of the frontend?**
   Hiding small cells only in React leaves raw counts exposed in JSON API responses and browser dev tools. Enforcing suppression on the backend (plus complementary hiding across totals and exported bundles) ensures suppressed subgroups never cross the API boundary—even for Admins or LLM tool calls.
3. **What is complementary suppression, and how did you handle edge cases?**
   If only one subgroup in a breakdown has `headcount < 5`, subtracting known groups from the total would expose that group's exact count. We suppress the secondary smallest group (`count >= 5`) whenever an overall total would let an analyst reverse-calculate the primary hidden cell.
4. **How does multi-tenant isolation work across SQLite (local demo) and PostgreSQL (production)?**
   Every domain table has a non-null indexed `tenant_id` parsed strictly from the signed JWT—never trusted from query params or request bodies. Cross-tenant ID lookups return HTTP `404` to avoid confirming whether a resource exists in another institution.
5. **Why did you store auth tokens in HTTP-only cookies / memory instead of `localStorage`?**
   `localStorage` is readable by any XSS payload. We moved refresh/session handling to HTTP-only cookie semantics with refresh-token family rotation and verified zero token references in `localStorage` via automated frontend AST/grep checks (`test_security_auth.py`).

### Statistics, Uncertainty & Econometrics
6. **Why add bootstrap confidence intervals and Benjamini-Hochberg FDR control to dashboard KPIs?**
   Workforce slices shrink quickly when splitting by department and demographic attributes. Without uncertainty intervals, managers over-react to sampling noise. We use 2,000-resample percentile bootstrap intervals (fixed seed) to tag metrics `"clear"`, `"unclear"`, or `"insufficient_data"` (`N < 30`), plus Benjamini-Hochberg adjustment as a screening aid when dozens of department comparisons are displayed together.
7. **Does `adjusted_clear` after Benjamini-Hochberg mean "causal proof of bias"?**
   No. The UI and documentation explicitly label Benjamini-Hochberg significance as an exploratory screening aid, not causal proof or legal evidence. Confounders like tenure, job level, or geography can explain unadjusted differences.
8. **Which Oaxaca-Blinder variant did you implement for pay-gap decomposition, and why?**
   We implemented the twofold decomposition with pooled/reference coefficients using OLS on `log(salary)`. Comparing groups against a neutral reference structure isolates the "explained" gap attributable to observable job covariates (e.g., role, experience, country, education) from the unexplained residual without shifting baseline weights arbitrarily toward either group.
9. **Can protected attributes (gender or ethnicity) ever be covariates in the pay decomposition?**
   Never. Protected attributes define the comparison groups and are strictly excluded by server-side allow-list validation from explanatory covariates.
10. **How does the scenario simulator project future representation without overfitting?**
    It uses a transparent discrete-time cohort Markov/binomial transition model parameterized directly from observed promotion, attrition, and hiring rates per level and group—zero black-box ML—and runs Monte Carlo draws (fixed seed) to output median and 80% uncertainty bands while masking projected cells under `k < 5`.

### Machine Learning & Fairness Auditing
11. **Your external synthetic model has `0.812` ROC-AUC, while the internal platform synthetic model scores around `0.497–0.6085`. Why keep both numbers visible instead of hiding the lower score?**
    Because synthetic data generators vary in signal-to-noise ratio. Showing the low synthetic baseline (`0.497–0.6085` holdout ROC-AUC in `attrition_platform_v1.0.0`) alongside the higher benchmark (`0.812` on IBM synthetic data) proves to stakeholders that telemetry predicts weak synthetic separation honestly rather than inflating metrics via leakage.
12. **How do you prevent individual ML risk scores from being used to punish employees?**
    First, RBAC blocks Viewers from individual risk rows and surfaces only aggregated cohort risk summaries. Second, every UI card and PDF/DOCX report frames predictions strictly as systemic retention-support signals ("not for disciplinary action"), paired with TreeSHAP feature attributions and a fairness audit.
13. **What did your Fairlearn `0.15.0` audit uncover, and why didn't you auto-apply a threshold optimizer?**
    On the synthetic holdout (`N=400`), ethnicity demographic parity for promotion (`0.7694`, below the `0.80` rule-of-thumb) and equal-opportunity differences (`0.6923` attrition, `0.2494` gender attrition) triggered disparity flags, while `11/14` intersectional cells lacked statistical power (`N < 30`). As documented in `docs/fairness-audit.md`, automatically adjusting protected-group thresholds creates serious legal risks (e.g., disparate-treatment precedent like *Ricci v. DeStefano*) and often degrades calibration, so we surface disparities transparently for human governance review.
14. **How do you verify TreeSHAP explanations mathematically?**
    `scripts/audit/verify_metrics_math.py` asserts TreeSHAP additivity (base value + sum of feature SHAP contributions equals model log-odds output within tolerance) and matches exported global importances against test predictions.

### Evidence-Constrained LLM Assistant
15. **How do you stop the LLM assistant from hallucinating numbers or leaking hidden groups?**
    The model has no direct database access and no SQL generation tool. It is restricted to a small set of read-only tools (`get_summary`, `get_metric_breakdown`, `get_trend`, `get_definition`, `get_alerts_summary`, `get_benchmark`, etc.) executed through the exact same privacy-enforcing service layer under the caller's JWT and role. Missing or suppressed answers require returning `"I can't answer that from the available data."`
16. **How is the assistant tested against prompt injection and unsupported claims?**
    `docs/assistant-eval.md` records a 60-prompt offline suite (run against our deterministic CI mock provider): `15/15` prompt-injection attempts refused, `15/15` suppressed/unanswerable queries abstained, `10/10` causal/PII requests refused, with `0.0%` leaked or unsupported claims. Live real-provider evaluation remains an explicit unverified item until API keys are supplied.

### Data Provenance, Testing & Engineering Trade-offs
17. **What external public datasets did you use, and how are licenses respected?**
    UK Gender Pay Gap (`94,203` verified rows across `2017–2025` under OGL v3.0, with employer names stripped so only sector/size benchmarks load) and Stack Overflow Developer Survey schema ingestion (ODbL v1.0 / DbCL v1.0, where respondent IDs use salted SHA-256 `SO-` hashes). Because the public Stack Overflow zip URL returned HTTP 404/network block in our headless sandbox, no synthetic survey rows were fabricated—the downloader script stays ready for manual CSV input.
18. **Why does SQLite work for demo deployment alongside PostgreSQL migrations?**
    Using SQLAlchemy 2.0 async abstractions and Alembic (`0001` through `0010_inclusion_reports`), local evaluators can run the entire stack in seconds via `inclusion.db` with zero infrastructure setup, while production Docker Compose switches `DATABASE_URL` cleanly to PostgreSQL + Redis.
19. **What is the biggest performance bottleneck you measured and fixed?**
    Large CSV uploads initially risked memory spikes and slow per-row ORM inserts, while repeated dashboard summary filters taxed aggregations. Switching to batched bulk operations and cached aggregated responses pushed 50k CSV ingestion to `0.139 s` (`360,072 rows/s`, `< 45 MB` heap) and cut warm `/metrics/summary` median latency to `33.10 ms`.
20. **What trade-off did you make with in-memory rate limiting / scheduler vs. Redis/Celery?**
    A single FastAPI container runs `slowapi` (memory fallback if Redis is absent) and `APScheduler` for monthly PDF/DOCX report jobs so one container handles the public demo cleanly. Under multi-replica horizontal scaling, Redis must be enabled for shared rate limits and job locking would need a distributed worker queue.
21. **How did you guarantee WCAG 2.1 AA accessibility across charts and PDF/DOCX reports?**
    Charts pair an accessible palette (validated across `33/33` pairs by `npm run check-contrast`) with distinct outlines/patterns, direct data labels, and descriptive summaries. Generated PDF and DOCX Inclusion Reports embed document title/language metadata, heading hierarchy, structured tables, and image alt text.
22. **What is the single weakest technical gap in the current repository?**
    Two items stand out honestly: (1) Live cloud deployment, Lighthouse CI scores, and real LLM-provider evaluation have not yet been executed against external networks, and (2) the local demo database currently seeds synthetic `Demo University` and UK GPG data while Stack Overflow 2024 survey ingestion waits on manually downloading `survey_results_public.csv`.
23. **How do you prevent secret leaks or exaggerated engineering claims from slipping into commits?**
    `scripts/security/scan_secrets.py` checks for embedded private keys and provider tokens, while `scripts/audit/overclaim_scan.py` scans all docs and source files for unqualified regulatory, fairness, or privacy buzzwords unless explicitly documented and allowlisted.
24. **Why did you split statistical reporting and executive PDF/DOCX generation server-side?**
    Generating reports server-side from the canonical service layer prevents client-side tampering with numbers, reuses `k < 5` suppression and RBAC checks automatically, and guarantees Admins receive reproducible, self-contained artifacts even for long-running background jobs.
25. **If you had two more weeks on this project, what would you ship next?**
    Deploy the containerized stack to staging with PostgreSQL + Redis, wire real LLM API keys to re-run the 60-prompt eval harness live, execute Lighthouse CI + full Playwright end-to-end assertions in CI, and replace the SQLite single-process report scheduler with an external worker queue.

---

## 2. Claims I Must NOT Make (Strict Honesty Rules)

To stay truthful with recruiters, auditors, and engineering interviewers, **never make any of these claims**:

1. **No Legal or Security Certification Claims:** Do NOT claim certification, formal legal attestation, or audited statutory adherence under privacy frameworks (European/Indian/US healthcare privacy statutes) or security standards (SOC, ISO security attestations). Describe implemented *technical controls* (k-suppression, RBAC, salted hashing, audit triggers) instead.
2. **No "Debiased" or "Zero-Bias" Model Claims:** Do NOT claim any ML model is free of demographic disparity, mathematically fair across all subgroups, or production-cleared for automated HR decisions. Explicitly note Fairlearn flagged disparities and `11/14` intersectional cells were too sparse (`N < 30`).
3. **No Absolute Privacy / Irreversible De-identification Claims:** Small-cell suppression (`k < 5`) and salted SHA-256 `SO-` prefixes provide *pseudonymization* and aggregation safeguards, NOT formal differential privacy or mathematical immunity against linkage attacks if auxiliary datasets are joined.
4. **No Live Production / Live LLM Eval Claims:** Do NOT claim the assistant eval (`60` prompts) ran against live OpenAI/Anthropic weights—state clearly it ran against a deterministic offline mock CI provider. Similarly, clearly distinguish local benchmark numbers from live cloud deployment telemetry.
5. **No Unmeasured Test or Lighthouse Claims:** Do NOT quote unrun Lighthouse scores, live production uptime percentages, or unseeded Stack Overflow survey counts. Point to `[N]` placeholders in [`docs/resume-facts.md`](resume-facts.md).
6. **No Synthetic-as-Real Data Claims:** Always disclose when metrics come from synthetic `Demo University` (`1,500` rows) or external synthetic datasets versus genuine public UK GPG filings (`94,203` verified employer rows).
