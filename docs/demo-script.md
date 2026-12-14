# Inclusion Analytics Platform — Timed 8-Minute Evaluator Demo Script

> **Document Type**: Live Demonstration & Defense Guide  
> **Applies to Version**: v1.0.0  
> **Audience**: Examiners, Evaluation Panel, Institutional Stakeholders  
> **Target Run Time**: Exactly 8 Minutes (480 Seconds)  
> **Prerequisite Script**: `python scripts/reset_demo.py` (Resets data to pristine demo state in < 10 seconds)

---

## 1. Pre-Demo Checklist (Complete 10 Minutes Before Presentation)

Execute these checks before the evaluation begins:

- [ ] **Reset Database State**: Run `python scripts/reset_demo.py` from workspace root.
  * *Verifies*: Pristine state, account lockouts cleared, 1,500 demo records seeded, baseline alerts ready.
- [ ] **Start Backend**: `uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload` (inside `inclusion-analytics/backend`).
  * Verify in browser: `http://127.0.0.1:8000/health` returns `HTTP 200 OK`.
- [ ] **Start Frontend**: `npm run dev` (inside `inclusion-analytics/frontend`).
  * Verify in browser: `http://localhost:3000` loads landing page.
- [ ] **Browser Window 1 (Admin Session - Chrome Normal)**:
  * Open `http://localhost:3000/login`.
  * Set Browser Zoom: Exactly **100%** (`Ctrl + 0`).
  * Pre-fill: `admin@demo.com` / `DemoAdmin123!`.
- [ ] **Browser Window 2 (Viewer Session - Chrome Incognito or Firefox)**:
  * Open `http://localhost:3000/login`.
  * Set Browser Zoom: Exactly **100%**.
  * Pre-fill: `viewer@demo.com` / `DemoViewer123!`.
- [ ] **Browser Window 3 (Tenant B Isolation Proof - Secondary Tab)**:
  * Pre-fill: `admin@other.edu` / `OtherAdmin123!`.
- [ ] **Audio / Screen**: Close background notifications (Slack, Teams, WhatsApp, Discord).

---

## 2. Timed 8-Minute Walkthrough Protocol

```
+---------------------------------------------------------------------------------------------------+
| 00:00 - 01:00  Problem Context & SDG 10 Alignment | Role-Based Entry                             |
| 01:00 - 02:30  Executive Dashboard & The Privacy Suppression Moment (k < 5 Rule)                  |
| 02:30 - 04:00  Individual Risk Insights & TreeSHAP Waterfall Explanation                          |
| 04:00 - 05:00  Algorithmic Fairness Audit & Ethical Guardrails                                    |
| 05:00 - 06:15  Alert Engine Drill-Through & Auto-Resolution Lifecycle                             |
| 06:15 - 07:15  Role Restrictions (Admin vs Viewer) & Multi-Tenant Isolation Proof                 |
| 07:15 - 08:00  Architecture Summary, Limitations Disclosure & Conclusion                           |
+---------------------------------------------------------------------------------------------------+
```

---

### Minute 00:00 – 01:00: Problem Context & Role-Based Entry

- **Screen / URL**: `http://localhost:3000` (Landing Page) -> Click **Sign In**.
- **User Role**: Primary Tenant Admin (`admin@demo.com`).
- **Exact Clicks**:
  1. Hover over the hero banner: "Institutional Diversity, Equity & Retention Intelligence".
  2. Click **Sign In** in the top right.
  3. Enter email `admin@demo.com`, password `DemoAdmin123!`, click **Log In**.
- **Verbatim Talking Points**:
  > *"Good morning, examiners. Higher education institutions and enterprises face a critical challenge: achieving United Nations Sustainable Development Goal 10—Reduced Inequalities—while protecting individual privacy and adhering to anti-discrimination laws.*
  > 
  > *Traditional HR analytics either expose small minority cohorts to re-identification or rely on opaque black-box algorithms. We built the Inclusion Analytics Platform to solve both.*
  > 
  > *Notice that we log in under a scoped institutional tenant: Demo University. All sessions are bound by 15-minute cryptographically signed JWTs with SHA-256 rotated refresh tokens and strict row-level isolation."*

---

### Minute 01:00 – 02:30: Executive Dashboard & The Privacy Suppression Moment

- **Screen / URL**: `http://localhost:3000/dashboard`
- **User Role**: Admin (`admin@demo.com`).
- **Exact Clicks**:
  1. Arrive on Dashboard. Point to the 4 Top KPI Cards: **Representation Ratio (34.2%)**, **Unadjusted Pay Gap (8.4%)**, **Promotion Velocity Gap (11.2pp)**, and **Predicted Turnover (16.2%)**.
  2. Scroll down to the **Departmental Demographic Heatmap**.
  3. Locate the department row: **Natural Sciences** or **Specialized Research**.
  4. Point out the suppressed cell: labeled **`<5 (Suppressed)`** with a lock icon.
  5. Hover over the tooltip explaining the suppression.
- **Verbatim Talking Points**:
  > *"On the Executive Dashboard, institutional leadership gets an immediate pulse across key equity metrics. But here is our first key differentiator: privacy-by-design.*
  > 
  > *Look at this cell in the Specialized Research department under the Pacific Islander cohort. Instead of displaying a raw headcount of 2 or 3 employees, the system enforces our strict Primary Privacy Suppression rule: any group with fewer than 5 individuals is mathematically masked.*
  > 
  > *More importantly, notice that the adjacent subgroup is also masked. That is our Complementary (Secondary) Suppression algorithm at work. If we only masked one cell in a row of known totals, an insider could easily deduce the exact value by subtraction. We eliminate that re-identification vulnerability completely."*

---

### Minute 02:30 – 04:00: Individual Risk Insights & TreeSHAP Waterfall Explanation

- **Screen / URL**: `http://localhost:3000/insights/attrition-risk`
- **User Role**: Admin (`admin@demo.com`).
- **Exact Clicks**:
  1. Click **Risk Insights** in the left navigation sidebar.
  2. Observe the departmental turnover risk distribution chart.
  3. Scroll to the **Risk Cohort Table**. Select employee `EMP-1082` (Engineering, Senior).
  4. Click **View Explanation**. The **SHAP Waterfall Attribution Chart** opens.
  5. Point to the positive contribution bars (red) and negative contribution bars (green).
  6. Point to the mandatory statutory footer disclaimer.
- **Verbatim Talking Points**:
  > *"Next, we examine predictive decision support. The platform uses a gradient-boosted decision tree pipeline to forecast retention risks without ever using protected demographic attributes as input features.*
  > 
  > *For Employee EMP-1082, rather than returning an unexplainable probability score, the platform renders an exact TreeSHAP waterfall decomposition.*
  > 
  > *The base rate across the institution is 16.5%. For this employee, lower comparative compensation relative to the job-level median (+0.14 log-odds) and tenure at the promotion threshold (+0.09 log-odds) elevated their risk to the moderate tier.*
  > 
  > *Critically, note the legal disclaimer at the bottom: our explanations strictly report mathematical associations, not causation. We require human-in-the-loop review before any retention intervention is initiated."*

---

### Minute 04:00 – 05:00: Algorithmic Fairness Audit & Ethical Guardrails

- **Screen / URL**: `http://localhost:3000/insights/attrition-risk` (Fairness Tab) or `/admin/fairness`
- **User Role**: Admin (`admin@demo.com`).
- **Exact Clicks**:
  1. Click on the **Fairness & Disparity Audit** tab.
  2. View the **Demographic Parity Ratio** (Gender: 0.9025 - PASS; Ethnicity: 0.7694 - FLAGGED).
  3. View the **Equal Opportunity (True Positive Rate) Disparity**.
  4. Point to the low-sample cohort badge: *"11 Intersectional cohorts suppressed ($N < 30$)"*.
- **Verbatim Talking Points**:
  > *"How do we verify the model itself is not biased? We integrate an automated Fairlearn disparity audit directly into the platform lifecycle.*
  > 
  > *Our gender demographic parity ratio is 0.9025, comfortably exceeding the standard EEOC four-fifths (0.80) threshold. However, for ethnicity in the promotion model, the parity ratio is 0.7694. Rather than hiding this, the platform immediately flags it in amber for administrative review.*
  > 
  > *Furthermore, in compliance with Title VII of the Civil Rights Act of 1964 and the landmark Supreme Court ruling in Ricci v. DeStefano, we reject group-specific thresholds. The model applies a single calibrated decision boundary across all employees."*

---

### Minute 05:00 – 06:15: Alert Engine Drill-Through & Auto-Resolution Lifecycle

- **Screen / URL**: `http://localhost:3000/alerts`
- **User Role**: Admin (`admin@demo.com`).
- **Exact Clicks**:
  1. Click **Alerts** in the top navigation. Note the badge showing active notifications.
  2. Select the top alert: *"Promotion velocity gap exceeds 10.0pp in Engineering"*.
  3. Click **Investigate**. Show the demographic breakdown modal.
  4. Click **Acknowledge** (State transitions from `Open` to `Acknowledged`).
  5. Enter a resolution comment: *"Initiated dean-level mentorship review for Q1 cohorts."*
  6. Click **Mark Resolved** (State transitions to `Resolved`).
- **Verbatim Talking Points**:
  > *"Platform alerts are not static emails; they are an automated regulatory and equity monitoring pipeline evaluated on every snapshot ingestion.*
  > 
  > *Here, the alert engine detected that the promotion velocity gap in Engineering reached 11.2 percentage points, exceeding our institutional threshold of 10.0.*
  > 
  > *Notice the full lifecycle: an administrator acknowledges the finding, records the institutional action taken, and resolves the issue. Every click generates an immutable SHA-256 audit log entry recording who investigated, when, and from what IP address."*

---

### Minute 06:15 – 07:15: Role Restrictions (Admin vs Viewer) & Multi-Tenant Isolation

- **Screen / URL**: Switch to Window 2 (`viewer@demo.com`) and Window 3 (`admin@other.edu`).
- **User Role**: Viewer (`viewer@demo.com`) then Other Tenant Admin (`admin@other.edu`).
- **Exact Clicks**:
  1. Switch to the Viewer window: Notice that the **Upload Dataset** button is completely hidden.
  2. On the Viewer Dashboard, show that the **Unadjusted Pay Gap** metric card is masked with a padlock: *"Restricted: Requires Administrative Privileges"*.
  3. Switch to Window 3 (`admin@other.edu`): Log in.
  4. Show the Dashboard: total headcount is 0 or distinct, datasets uploaded by Demo University are completely invisible.
- **Verbatim Talking Points**:
  > *"Role-based access control and tenant isolation are enforced at the database query level, not just visually in the frontend.*
  > 
  > *Here, logged in as Viewer, sensitive compensation figures and the upload interface are strictly forbidden. When a viewer attempts to query the pay gap endpoint directly via the API, the backend returns HTTP 403 Forbidden.*
  > 
  > *Now look at Window 3, where we are logged in as 'Other Institute'. Thanks to row-level tenant partitioning on every PostgreSQL table, Tenant B cannot view a single employee, metric, or alert belonging to Demo University."*

---

### Minute 07:15 – 08:00: Architecture Summary, Honest Limitations & Conclusion

- **Screen / URL**: `http://localhost:3000/dashboard`
- **Verbatim Talking Points**:
  > *"To conclude: the Inclusion Analytics Platform delivers an end-to-end stack: FastAPI with async SQLAlchemy and PostgreSQL, Next.js 14 with Tailwind CSS, and a scikit-learn/XGBoost ML engine.*
  > 
  > *In keeping with engineering honesty, we disclose three known limitations: first, historical HR data reflects past institutional promotion patterns; second, models require a minimum of 200 records to calibrate; third, small-sample departments under 5 employees cannot display individual metrics without violating privacy.*
  > 
  > *We have verified this platform with 108 unit and integration tests, automated chaos benchmarks, and full WCAG 2.1 AA accessibility. Thank you, and we welcome your questions."*

---

## 3. "What If It Breaks" Fallback Runbook

| Symptom / Failure | Immediate 10-Second Fix | Secondary Backup Action |
| :--- | :--- | :--- |
| **Login fails with 401 (Locked account)** | Run `python scripts/reset_demo.py` from root workspace. | Check credentials: `admin@demo.com` / `DemoAdmin123!`. |
| **Port 8000 already in use** | `Get-Process python \| Stop-Process -Force` then restart uvicorn. | Run uvicorn on port 8001 and set `NEXT_PUBLIC_API_URL=http://127.0.0.1:8001`. |
| **Swagger UI `/docs` is blank** | Use `http://127.0.0.1:8000/redoc` or `http://127.0.0.1:8000/openapi.json`. | Hard refresh browser: `Ctrl + Shift + R`. |
| **Network disconnection during demo** | Platform is 100% offline-ready; local SQLite and local Next.js require zero external internet. | Proceed normally—no external CDNs or APIs are needed. |
| **Frontend fails to compile** | Check `inclusion-analytics/frontend/.next` cache; run `npm run dev`. | Use pre-recorded backup walkthrough video: `docs/demo-video-link.md`. |

