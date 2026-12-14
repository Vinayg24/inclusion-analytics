# Manual QA Test Script — Inclusion Analytics Drill-Down Analytics

> **Scope**: Route `/dashboard/[metric]` (`representation` | `promotion-gap` | `pay-gap` | `attrition`)  
> **Key Standards**: WCAG 2.1 AA contrast compliance, yellow contrast invariants, k-anonymity privacy ($k \ge 5$), zero cumulative layout shift (CLS), keyboard-only navigability.

---

## 1. Test Matrix Dimensions

| Dimension | Permutations |
|---|---|
| **Metrics (4)** | `representation`, `promotion-gap`, `pay-gap`, `attrition` |
| **Views (5)** | `Chart View`, `Disparity Heatmap`, `Longitudinal Trend`, `Breakdown Table`, `Compare Mode` |
| **Themes (2)** | Light (`#FFF0D5` canvas, `#FFFBF2` surface) &amp; Dark (`#0A1B2C` canvas, `#12293F` surface) |
| **Viewports (2)** | Mobile (`360px × 640px`) &amp; Desktop (`1280px × 800px`) |
| **Roles (2)** | `admin@demo.com` (full privileges) &amp; `viewer@demo.com` (read-only, pay-gap blocked) |
| **Interaction** | Keyboard-only (`Tab`, `Shift+Tab`, `Enter`, `Space`, `Arrow Keys`, `Escape`) |

---

## 2. Step-by-Step Test Procedure

### Section A: Metric Parameter Validation & Role Authorization
1. **Invalid Parameter Test**:
   - Navigate to `http://localhost:3000/dashboard/nonexistent-metric`.
   - **Expected**: Triggers Next.js `notFound()`, rendering the custom 404 page with return link.
2. **Viewer Pay Gap Restriction (HTTP 403 State)**:
   - Sign in as `viewer@demo.com` / `DemoViewer123!`.
   - Navigate to `http://localhost:3000/dashboard/pay-gap`.
   - **Expected**: Displays accessible 403 Forbidden Access screen ("Institutional Compensation Data Protected").
   - **Expected**: Breadcrumbs show `Home > Overview > Analytics Drilldown`. Direct return button navigates back to `/dashboard`.
3. **Admin Pay Gap Access**:
   - Sign in as `admin@demo.com` / `DemoAdmin123!`.
   - Navigate to `http://localhost:3000/dashboard/pay-gap`.
   - **Expected**: Full access to pay disparity metrics, breakdown table, and CSV download button.

---

### Section B: Header & Collapsible Worked Example
1. Open any valid metric (e.g. `/dashboard/representation`).
2. Press `Tab` until the **"How to read this metric"** button receives focus ring.
3. Press `Enter` or `Space`:
   - **Expected**: `aria-expanded` toggles to `true`.
   - **Expected**: Accordion slides open displaying the verbatim plain-language definition, targets (Parity, Favorable, Disparity), and worked example from institutional data.
4. Press `Enter` again:
   - **Expected**: Accordion closes and focus remains on the button.

---

### Section C: Summary Strip Mini Stat Tiles
1. Inspect the 3 tiles: **Widest Deficit**, **Strongest / Most Improved**, and **Privacy Protected**.
2. Hover over any tile:
   - **Expected**: Tile lifts gently (`-translate-y-0.5`) with shadow accent.
3. Focus tile using keyboard and press `Enter`:
   - **Expected**: URL query parameter updates (e.g. `?dept=Legal+%26+Compliance`), immediately filtering the view to that department.

---

### Section D: Filter Bar (Desktop 1280px vs Mobile 360px)
1. **Desktop (1280px)**:
   - Use Dimension buttons (`gender`, `ethnicity`, `intersectional`) &rarr; active button receives primary background.
   - Use Department dropdown to add `Engineering` &rarr; removable chip appears below with accessible remove button.
   - Click "Clear filters" &rarr; resets all filters and updates the cohort counter ("Showing X of Y cohorts").
2. **Mobile (360px)**:
   - Tap **"Filters"** pill button &rarr; bottom sheet slides up with modal focus trap.
   - Adjust Dimension, toggle department chips, and tap **"Apply Filters"**.
   - **Expected**: Sheet dismisses, URL updates with new search params, and filtered data displays.

---

### Section E: Visualisation Tabs & URL Synchronization
1. Press `Tab` to navigate through the 4 view tabs:
   - `Chart View` &rarr; URL updates to `?tab=chart`.
   - `Disparity Heatmap` &rarr; URL updates to `?tab=heatmap`.
   - `Longitudinal Trend` &rarr; URL updates to `?tab=trend`.
   - `Breakdown Table` &rarr; URL updates to `?tab=table`.
2. Refresh the browser at `http://localhost:3000/dashboard/representation?tab=heatmap`:
   - **Expected**: Directly renders the Heatmap tab without resetting to default.

---

### Section F: Heatmap Keyboard Navigation & Privacy Suppression
1. Select the **Disparity Heatmap** tab.
2. Focus the first cell (`Engineering, Female`) using `Tab`.
3. Press `ArrowRight`: Focus moves to `Engineering, Male`.
4. Press `ArrowDown`: Focus moves to `Sales, Male`.
5. Press `ArrowLeft`: Focus moves to `Sales, Female`.
6. Press `ArrowUp`: Focus moves back to `Engineering, Female`.
7. Navigate to a suppressed cell (`Legal & Compliance, Non-Binary`):
   - **Expected**: Cell shows hatched background with a lock icon.
   - **Expected**: `aria-label` announces `"Legal & Compliance, Non-Binary, Hidden for privacy"`.
   - **Expected**: No raw numerical values are displayed anywhere in DOM or tooltip.

---

### Section G: Trend Chart Series Toggles & Brush
1. Select the **Longitudinal Trend** tab.
2. Use keyboard to tab into the legend series buttons (e.g. `Female`, `Asian`, `Black`, `Hispanic`).
3. Press `Enter` on `Female`:
   - **Expected**: `aria-pressed` toggles from `true` to `false`.
   - **Expected**: The corresponding line dims/hides on the chart.
4. Select the **Last 4 Cycles** range brush:
   - **Expected**: Chart zooms to the most recent 4 monthly snapshots and updates X-axis labels.

---

### Section H: Breakdown Table, Sort & CSV Export
1. Select the **Breakdown Table** tab.
2. Press `Enter` on column header buttons (`Department`, `Group`, `Headcount`, `Group Value`, `Disparity`):
   - **Expected**: `aria-sort` toggles between `ascending` and `descending`.
   - **Expected**: Rows re-order deterministically.
3. Inspect suppressed rows:
   - **Expected**: Cohorts smaller than 5 individuals show `"Hidden (< 5)"` with a gold lock icon, and difference displays `"—”`.
4. As Admin, click **"Download CSV"**:
   - **Expected**: Browser downloads `<metric>_breakdown_report.csv` with privacy suppression preserved in CSV text.
5. Resize viewport to 360px:
   - **Expected**: Table seamlessly shifts to stacked responsive cards.

---

### Section I: Compare Mode
1. Click the **"Compare Mode"** button in the header bar.
2. Select **Cohort A** (`Engineering — Female`) and **Cohort B** (`Sales — Female`).
3. **Expected**: Displays side-by-side cards with metric values and an automated analytical takeaway (e.g. *"Engineering maintains a 0.13 higher representation ratio than Sales..."*).

---

### Section J: Detail Slide-Out Panel
1. Click or press `Enter` on any row or chart bar.
2. **Expected**: Slide-out drawer opens from right with background backdrop.
3. **Focus Trap Test**: Press `Tab` repeatedly &rarr; focus cycles strictly within the drawer (`Close button` &rarr; `Alerts link` &rarr; `Dismiss button`).
4. **Escape Key Test**: Press `Escape`:
   - **Expected**: Panel dismisses smoothly, and focus returns to the initiating row/trigger.
5. When opening a suppressed cohort ($k < 5$):
   - **Expected**: Displays Confidential Micro-Cohort notice; numerical value and sparkline are masked.

