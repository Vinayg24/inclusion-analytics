# Explainable Inclusion Analytics Platform — Manual Verification Script

This document details the end-to-end manual verification procedure for the Frontend Authentication, Role-Based Experience, and Privacy-Protected Analytics interface.

---

## 1. Test Personas & Credentials

| Persona | Email | Password | Role | Permissions |
| :--- | :--- | :--- | :--- | :--- |
| **Institutional Admin** | `admin@demo.com` | `DemoAdmin123!` | `admin` | Full Access: Ingest datasets, configure institutional thresholds ($k \ge 5$), manage audit trails, invite members. |
| **Institutional Viewer** | `viewer@demo.com` | `DemoViewer123!` | `viewer` | Read-Only: Review published disparity snapshots, alerts, profile settings. Restricted from upload and tenant configuration. |

---

## 2. Test Environments & Responsive Matrix

Execute the tests across three standard viewports:
1. **Mobile (360px × 800px)**: Bottom navigation bar, collapsed mobile brand header, drawer menu.
2. **Tablet (768px × 1024px)**: Collapsible sidebar (72px collapsed), top bar with breadcrumbs.
3. **Desktop (1280px × 900px)**: Persistent 240px deep blue sidebar, split-screen auth layout, full data tables.

Both **Light Theme** (Cream `#FFF0D5` canvas, Deep Blue `#07518A` primary) and **Dark Theme** (Navy `#0B1E2D` canvas, `#FFF0D5` text) must be verified.

---

## 3. Step-by-Step Verification Scenarios

### Scenario 1: Authentication & Generic Credential Validation
* **Route**: `/login`
* **Test Steps**:
  1. Open `/login` in a clean browser session.
  2. Attempt submission with empty email and password.
     - *Expected*: Form prevents submission, renders error summary with `aria-live="polite"`, and focuses the email input field.
  3. Enter valid email `admin@demo.com` but incorrect password `WrongPassword999!`. Click **Sign In**.
     - *Expected*: Button displays loading spinner. Returns generic error message: *"Email or password is incorrect"*. Note that it never discloses whether the email or password was invalid.
  4. Toggle the password visibility icon (eye / eye-off button).
     - *Expected*: Focus remains unbroken; password characters reveal/conceal seamlessly; button has `aria-pressed` and `aria-label`.
  5. Enter `DemoAdmin123!` and click **Sign In**.
     - *Expected*: Successful authentication, sets secure `httpOnly` cookies (`ia_access_token`, `ia_refresh_token`), and redirects to `/dashboard`.

### Scenario 2: Two-Step Institution Onboarding (Register Flow)
* **Route**: `/register`
* **Test Steps**:
  1. Click **Register your institution** link from the login card.
  2. **Step 1 (Institution Profile)**:
     - Enter Institution Name: `"Metropolitan State University"`
     - Enter Domain: `"metro.edu"`
     - Click **Continue to Admin Account**.
  3. **Step 2 (Admin Account)**:
     - Notice stepper indicates Step 2 is active.
     - Type in password field: `"abc"`.
     - *Expected*: Live password strength meter displays *"Weak"* with red bar; checklist flags missing length, uppercase, number, and special character.
     - Type strong password: `"MetroAdmin2026!"`.
     - *Expected*: Bar turns green, rating updates to *"Strong"*, all 5 checklist indicators turn green with checkmarks.
  4. Click the **Back** button.
     - *Expected*: Returns to Step 1. Both `"Metropolitan State University"` and `"metro.edu"` are preserved without loss.
  5. Click **Continue** and submit the registration.
     - *Expected*: Account created via `POST /tenants`, auto-authenticates, and lands on `/dashboard` with a welcome banner.

### Scenario 3: Admin Role Experience
* **Logged in as**: `admin@demo.com`
* **Verification**:
  1. **Top Bar**:
     - Check email shows `admin@demo.com`.
     - Check role badge displays **Admin** with `<ShieldCheck>` icon in primary blue.
  2. **Left Sidebar (Navigation)**:
     - Verify full 5 navigation links appear:
       - **Dashboard** (`/dashboard`)
       - **Upload Data** (`/upload`)
       - **Alerts** (`/alerts`)
       - **Audit Log** (`/audit-log`)
       - **Settings** (`/settings`)
     - Active link displays the 4px vertical **Electric Yellow (`#F5E500`)** indicator bar on deep blue.
  3. **Dashboard Page**:
     - "Onboarding Checklist" card is visible with progress bar (33% completed).
     - Quick action buttons to upload datasets and invite team members are accessible.
  4. **Upload Interface (`/upload`)**:
     - Drag-and-drop zone with CSV/XLSX support.
     - Ingestion schema specifications clearly detail required (`employee_id`, `department`, `gender`, `ethnicity`, `tenure`, `job_level`) and optional columns.
  5. **Tenant Configuration (`/settings/tenant`)**:
     - Admin can modify suppression threshold ($k = 5$) and toggle complementary suppression.

### Scenario 4: Viewer Role Experience & 403 Forbidden Guard
* **Logged in as**: `viewer@demo.com`
* **Verification**:
  1. **Top Bar**:
     - Check email shows `viewer@demo.com`.
     - Check role badge displays **Viewer** with `<Eye>` icon.
  2. **Left Sidebar (Navigation)**:
     - Verify only 3 links appear:
       - **Dashboard** (`/dashboard`)
       - **Alerts** (`/alerts`)
       - **Settings** (`/settings`)
     - Links to **Upload Data** and **Audit Log** are completely omitted from the sidebar and mobile drawer.
  3. **Dashboard Page**:
     - Onboarding checklist is omitted.
     - Shows calm informative banner: *"Institutional Read-Only Access"*.
     - Shows preview cards for upcoming predictive SHAP models with layout-matching skeletons.
  4. **Strict URL Tampering / Role Guard**:
     - Manually navigate to `http://localhost:3000/upload` or `/audit-log` or `/settings/tenant`.
     - *Expected*: Does NOT crash or show a blank white screen. Renders a friendly **403 Access Restricted** card stating:
       *"You don't have access to this page. This section is restricted to admin accounts."*
     - Contains a **Back to Dashboard** button that returns the user safely to `/dashboard`.

### Scenario 5: Privacy Protection & Complementary Suppression ($k \ge 5$)
* **Route**: `/dashboard` and `/alerts`
* **Verification**:
  1. Locate the **Executive Leadership** department row in the Disparity Snapshot table.
  2. Headcount is 4 ($n < 5$).
  3. Verify that Female %, URM %, and Pay Ratio columns do NOT show numerical percentages or ratios.
  4. Columns explicitly display *"Suppressed (k < 5)"* with a default neutral badge *"Privacy Protected"*.
  5. Verify that complementary suppression prevents reverse-calculating these suppressed numbers from overall faculty totals.

### Scenario 6: Color Contrast & Yellow Rules Compliance
* **Rules Verified**:
  1. Electric Yellow (`#F5E500`) is **never** used as text or icons on cream/white surfaces.
  2. Electric Yellow is only used as:
     - 4px active indicator bar on the deep blue (`#07518A`) sidebar (contrast ratio 7.1:1).
     - Solid fill buttons/cards with deep blue text on it.
  3. All interactive elements have a minimum clickable/touch area of **44px × 44px**.
  4. Toggle Light and Dark mode using the sun/moon icon in the top bar:
     - Light mode: Warm cream background `#FFF0D5`, deep blue text `#1B2A3A`.
     - Dark mode: Deep navy background `#0B1E2D`, soft cream text `#FFF0D5`.
     - Preference persists across browser reloads via `ia_theme_preference`.

### Scenario 7: Keyboard Accessibility (Full Keyboard Navigation)
* **Verification**:
  1. Press `Tab` upon initial page load:
     - Skip link appears at the very top: *"Skip to main content"*. Pressing `Enter` jumps directly to `<main id="main-content">`.
  2. Navigate through the sidebar:
     - Visible 2px electric yellow focus ring appears around each navigation item on blue.
  3. In dialogs and modals:
     - Focus is trapped within the active modal; pressing `Escape` dismisses the modal and returns focus to the trigger button.

