import { test, expect } from "@playwright/test";

/**
 * Inclusion Analytics End-to-End Integration Suite.
 * Validates full Phase 3 capabilities across administrative workflows,
 * viewer restrictions, multi-tenant isolation, and ML graceful degradation.
 */

// ── Test Constants ─────────────────────────────────────────────────────────
const BASE_URL = process.env.PLAYWRIGHT_TEST_BASE_URL || "http://localhost:3000";

const TENANT_A_ADMIN = {
  email: "admin@demo.com",
  password: "DemoAdmin123!",
  tenantDomain: "demo.com",
};

const TENANT_A_VIEWER = {
  email: "viewer@demo.com",
  password: "DemoViewer123!",
  tenantDomain: "demo.com",
};

const TENANT_B_ADMIN = {
  email: "admin@other.edu",
  password: "OtherAdmin123!",
  tenantDomain: "other.edu",
};

// ── SCENARIO A: Full Administrative Workflow ──────────────────────────────
test.describe("Scenario A: Admin End-to-End Flow", () => {
  test("completes full cycle: login -> upload -> insights -> explanation -> alerts -> acknowledge", async ({ page }) => {
    // 1. Sign in as Admin
    await page.goto(`${BASE_URL}/login`);
    await page.getByLabel(/email address/i).fill(TENANT_A_ADMIN.email);
    await page.getByLabel(/password/i).fill(TENANT_A_ADMIN.password);
    await page.getByRole("button", { name: /sign in/i }).click();

    // Verify successful login lands on Dashboard
    await expect(page).toHaveURL(new RegExp(`${BASE_URL}/dashboard`));
    await expect(page.getByRole("heading", { name: /dashboard/i })).toBeVisible();

    // 2. Upload dataset flow
    await page.goto(`${BASE_URL}/upload`);
    await expect(page.getByText(/data ingestion pipeline/i)).toBeVisible();

    // Verify upload stepper renders
    const uploadInput = page.locator('input[type="file"]');
    if (await uploadInput.count() > 0) {
      // Create minimal valid CSV buffer
      const validCsv = [
        "employee_id,department,job_level,tenure,salary,promoted_flag,gender,ethnicity",
        "E101,Engineering,Senior,4.2,125000,0,Female,Asian",
        "E102,Engineering,Staff,6.1,145000,1,Male,White",
        "E103,Human Resources,Associate,2.0,65000,0,Female,Black",
        "E104,Legal,Director,8.5,160000,0,Non-Binary,Hispanic",
        "E105,Marketing,Senior,5.0,95000,1,Male,Asian",
      ].join("\n");

      await uploadInput.setInputFiles({
        name: "test_workforce_snapshot.csv",
        mimeType: "text/csv",
        buffer: Buffer.from(validCsv),
      });

      // Submit upload if interactive button present
      const uploadBtn = page.getByRole("button", { name: /upload and validate/i });
      if (await uploadBtn.isVisible()) {
        await uploadBtn.click();
      }
    }

    // 3. Return to Dashboard and check "Data as of" update
    await page.goto(`${BASE_URL}/dashboard`);
    await expect(page.getByText(/data as of/i)).toBeVisible();

    // Verify Needs Attention alert widget is rendered
    const needsAttentionWidget = page.locator('section[aria-label="Needs Attention Alerts Overview"]');
    await expect(needsAttentionWidget).toBeVisible();

    // 4. Navigate to Risk Insights (/insights/attrition-risk)
    await page.getByRole("link", { name: /risk insights/i }).first().click();
    await expect(page).toHaveURL(`${BASE_URL}/insights/attrition-risk`);

    // Verify Poster-mode Hero Band with non-causal headline and disclaimer
    await expect(page.getByText(/a decision-support tool, not a decision/i)).toBeVisible();
    await expect(page.getByText(/turnover risk profile by department/i)).toBeVisible();

    // Verify Global SHAP importance chart is rendered
    await expect(page.getByText(/key drivers of turnover across the institution/i)).toBeVisible();

    // 5. Open an individual employee explanation (/insights/explain/[employeeRef])
    const detailLink = page.getByRole("link", { name: /view attribution breakdown/i }).first();
    if (await detailLink.isVisible()) {
      await detailLink.click();
      await expect(page).toHaveURL(new RegExp(`${BASE_URL}/insights/explain/`));

      // Verify Waterfall Chart is rendered
      await expect(page.getByRole("img", { name: /attribution waterfall/i })).toBeVisible();

      // Verify Plain Language panel contains non-causal association statements
      await expect(page.getByText(/in plain language/i)).toBeVisible();
      const plainLanguageList = page.getByLabel(/plain language predictive associations/i);
      await expect(plainLanguageList).toBeVisible();

      // Verify Table Alternative button exists and opens accessible data table
      const viewTableBtn = page.getByRole("button", { name: /view as table/i });
      if (await viewTableBtn.isVisible()) {
        await viewTableBtn.click();
        await expect(page.getByRole("table", { name: /tabular attribution breakdown/i })).toBeVisible();
      }

      // Verify Mandatory Non-Causal Legal Disclaimer is present
      await expect(page.getByText(/this tool identifies statistical correlations/i)).toBeVisible();
    }

    // 6. Navigate to Alerts Registry (/alerts)
    await page.getByRole("link", { name: /alerts/i }).first().click();
    await expect(page).toHaveURL(`${BASE_URL}/alerts`);

    // Verify summary KPI tiles exist
    await expect(page.getByText("Open Alerts")).toBeVisible();
    await expect(page.getByText("Needs Action")).toBeVisible();

    // Verify alert cards/rows display dual-encoded severity (icon + text, never colour alone)
    const alertRow = page.locator('[role="button"][aria-label*="View alert details"]').first();
    await expect(alertRow).toBeVisible();

    // Open Alert Detail Drawer
    await alertRow.click();
    const drawer = page.locator('div[role="dialog"][aria-label="Alert Detail Panel"]');
    await expect(drawer).toBeVisible();

    // Verify Sparkline trend is rendered in drawer
    await expect(drawer.getByRole("img", { name: /disparity trend sparkline/i })).toBeVisible();

    // Verify Lifecycle Timeline is present
    await expect(drawer.getByText(/lifecycle history/i)).toBeVisible();

    // 7. Verify drill-through lands on pre-filtered breakdown
    const drillthroughBtn = drawer.getByRole("link", { name: /view breakdown/i });
    if (await drillthroughBtn.isVisible()) {
      const href = await drillthroughBtn.getAttribute("href");
      expect(href).toContain("/dashboard/");
    }

    // 8. Administrative action: Acknowledge alert with note
    const ackBtn = drawer.getByRole("button", { name: /acknowledge/i });
    if (await ackBtn.isVisible()) {
      await ackBtn.click();

      // Confirmation Modal
      const modal = page.locator('div[role="dialog"][aria-label="Confirm Action"]');
      await expect(modal).toBeVisible();
      await expect(modal.getByText(/consequences of acknowledging/i)).toBeVisible();

      const noteInput = modal.getByLabel(/administrative note/i);
      await noteInput.fill("Reviewing disparity metrics with Department Dean.");

      const confirmBtn = modal.getByRole("button", { name: /confirm acknowledgment/i });
      await confirmBtn.click();

      // Verify toast feedback
      await expect(page.getByText(/alert acknowledged/i)).toBeVisible();
    }
  });
});

// ── SCENARIO B: Viewer Restricted Access ──────────────────────────────────
test.describe("Scenario B: Viewer Access Boundaries", () => {
  test("allows aggregate metrics but strictly blocks individual employee predictions, explanation, and admin settings", async ({ page }) => {
    // 1. Sign in as Viewer
    await page.goto(`${BASE_URL}/login`);
    await page.getByLabel(/email address/i).fill(TENANT_A_VIEWER.email);
    await page.getByLabel(/password/i).fill(TENANT_A_VIEWER.password);
    await page.getByRole("button", { name: /sign in/i }).click();

    // Verify Dashboard loads
    await expect(page).toHaveURL(`${BASE_URL}/dashboard`);

    // 2. Risk Insights in Viewer Mode
    await page.goto(`${BASE_URL}/insights/attrition-risk`);
    await expect(page.getByText(/institutional aggregate mode/i)).toBeVisible();
    await expect(page.getByText(/turnover risk profile by department/i)).toBeVisible();
    await expect(page.getByText(/key drivers of turnover across the institution/i)).toBeVisible();

    // Individual employee list must be omitted or blocked
    await expect(page.getByText(/individual staff turnover predictions are restricted/i)).toBeVisible();

    // 3. Direct navigation to individual explain page yields 403 Forbidden
    await page.goto(`${BASE_URL}/insights/explain/EMP00142`);
    await expect(
      page.getByText(/administrator access required|forbidden|access restricted/i)
    ).toBeVisible();

    // 4. Alert registry in Viewer Mode
    await page.goto(`${BASE_URL}/alerts`);
    await expect(page.getByText(/alerts/i).first()).toBeVisible();

    // Acknowledge/Resolve buttons must not be interactive for Viewer
    const alertRow = page.locator('[role="button"][aria-label*="View alert details"]').first();
    if (await alertRow.isVisible()) {
      await alertRow.click();
      const drawer = page.locator('div[role="dialog"][aria-label="Alert Detail Panel"]');
      await expect(drawer).toBeVisible();

      // Acknowledge button must NOT exist for Viewer role
      await expect(drawer.getByRole("button", { name: /acknowledge/i })).toHaveCount(0);
    }

    // 5. Direct navigation to Alert Settings yields 403 screen
    await page.goto(`${BASE_URL}/settings/alerts`);
    await expect(page.getByText(/administrator access required/i)).toBeVisible();
  });
});

// ── SCENARIO C: Strict Multi-Tenant Boundary Isolation ────────────────────
test.describe("Scenario C: Cross-Tenant Isolation", () => {
  test("ensures Tenant B administrator cannot view Tenant A predictions, alerts, or employee records", async ({ page }) => {
    // 1. Sign in as Tenant B Admin (other.edu)
    await page.goto(`${BASE_URL}/login`);
    await page.getByLabel(/email address/i).fill(TENANT_B_ADMIN.email);
    await page.getByLabel(/password/i).fill(TENANT_B_ADMIN.password);
    await page.getByRole("button", { name: /sign in/i }).click();

    await expect(page).toHaveURL(`${BASE_URL}/dashboard`);

    // 2. Check Alerts - must not see Tenant A alerts
    await page.goto(`${BASE_URL}/alerts`);
    const tenantAAlertTitle = "Promotion velocity gap exceeds 15.0pp in Engineering";
    await expect(page.getByText(tenantAAlertTitle)).toHaveCount(0);

    // 3. Try to access Tenant A specific employee explanation
    await page.goto(`${BASE_URL}/insights/explain/EMP00142`);

    // Must show friendly not-found or access restricted, never Tenant A data
    await expect(
      page.getByText(/staff record not found|record unavailable|access restricted/i)
    ).toBeVisible();
    await expect(page.getByText("demo.com")).toHaveCount(0);
  });
});

// ── SCENARIO D: System Resilience & Graceful Degradation ──────────────────
test.describe("Scenario D: ML Component Graceful Degradation", () => {
  test("maintains full platform operation and calm notice when ML predictions are unavailable", async ({ page }) => {
    // Mock /api/ml/risk-summary and /api/ml/predictions returning model_unavailable
    await page.route("**/api/ml/**", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          state: "model_unavailable",
          message: "Retention risk classification model is temporarily offline for maintenance.",
          departments: [],
          total: 0,
          items: [],
        }),
      });
    });

    // 1. Login as Admin
    await page.goto(`${BASE_URL}/login`);
    await page.getByLabel(/email address/i).fill(TENANT_A_ADMIN.email);
    await page.getByLabel(/password/i).fill(TENANT_A_ADMIN.password);
    await page.getByRole("button", { name: /sign in/i }).click();

    // 2. Dashboard loads without 500 error
    await page.goto(`${BASE_URL}/dashboard`);
    await expect(page.getByRole("heading", { name: /dashboard/i })).toBeVisible();

    // 3. Navigate to Risk Insights - shows calm notice without crashing
    await page.goto(`${BASE_URL}/insights/attrition-risk`);
    await expect(
      page.getByText(/retention risk model currently unavailable|temporarily offline/i)
    ).toBeVisible();

    // Core application navigation and non-ML analytics remain fully accessible
    await expect(page.getByRole("link", { name: /dashboard/i }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: /alerts/i }).first()).toBeVisible();
  });
});

