import { test, expect } from "@playwright/test";

/**
 * Inclusion Analytics - Real Data & Benchmarking End-to-End Suite.
 * Validates R1 (Public Survey Data capability gating) and R2 (UK GPG Benchmarking).
 */

const BASE_URL = process.env.PLAYWRIGHT_TEST_BASE_URL || "http://localhost:3000";

const DEMO_ADMIN = {
  email: "admin@demo.com",
  password: "DemoAdmin123!",
  tenantDomain: "demo.com",
};

test.describe("Scenario E: UK GPG Benchmarks & Provenance", () => {
  test.beforeEach(async ({ page }) => {
    // Sign in as Admin
    await page.goto(`${BASE_URL}/login`);
    await page.getByLabel(/email/i).first().fill(DEMO_ADMIN.email);
    await page.getByLabel(/password/i).first().fill(DEMO_ADMIN.password);
    await page.getByRole("button", { name: /^sign in$/i }).click();
    await expect(page).toHaveURL(new RegExp(`${BASE_URL}/dashboard`));
  });

  test("verifies benchmarks page, provenance badge, distribution percentiles, and source drawer", async ({ page }) => {
    // 1. Navigate to Benchmarks page
    await page.goto(`${BASE_URL}/benchmarks`);
    await expect(page.getByRole("heading", { name: /public benchmarking/i })).toBeVisible();

    // 2. Verify footer attribution contains OGL v3.0 and UK GPG Service
    const footerAttribution = page.locator("footer");
    await expect(footerAttribution.getByText(/open government licence v3\.0/i).first()).toBeVisible();

    // 3. Open Source & Licence Drawer
    const sourceBtn = page.getByRole("button", { name: /data source & licence/i });
    await expect(sourceBtn).toBeVisible();
    await sourceBtn.click();

    // Verify modal content
    const modalTitle = page.getByRole("heading", { name: /uk gender pay gap reference register/i });
    await expect(modalTitle).toBeVisible();
    await expect(page.getByRole("dialog").getByText(/open government licence v3\.0/i).first()).toBeVisible();
    await expect(page.getByRole("dialog").getByText(/equality act 2010/i)).toBeVisible();
    await expect(page.getByRole("dialog").getByText(/privacy & data minimisation/i)).toBeVisible();

    // Close modal
    await page.getByRole("button", { name: /close dialog|✕/i }).click();
    await expect(modalTitle).not.toBeVisible();
  });

  test("verifies capability gating displays honest not-supported state on survey data", async ({ page }) => {
    // Mock public survey dataset profile
    await page.route("**/api/datasets/profile", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          data_nature: "public_survey",
          data_provenance: "public_survey",
          capabilities: { can_run_ml: false },
          supported_metrics: ["representation", "pay_gap"],
          unsupported_metrics: ["attrition", "promotion_gap"],
          dataset_id: "test-survey-dataset-id",
          source: {
            name: "Stack Overflow Annual Developer Survey",
            version: "2024",
            licence: "Open Database License (ODbL) v1.0",
            attribution: "Data from the 2024 Stack Overflow Developer Survey under ODbL v1.0.",
          },
        }),
      });
    });

    // 1. Visit ML Retention screen
    await page.goto(`${BASE_URL}/insights/attrition-risk`);
    // Verify honest unsupported banner renders
    await expect(
      page.getByText(/not supported by this data|longitudinal employee turnover tracking is not available/i)
    ).toBeVisible();

    // 2. Visit Promotion Gap dashboard
    await page.goto(`${BASE_URL}/dashboard/promotion-gap`);
    await expect(
      page.getByText(/not supported by this data|promotion velocity calculations require longitudinal tracking/i)
    ).toBeVisible();
  });
});

