import { test, expect } from "@playwright/test";
import path from "path";
import fs from "fs";

/**
 * Playwright Screenshot Capture Utility for README & Recruiter Review.
 * Captures Light Mode, Dark Mode, and Mobile Viewport screenshots of the live dashboard
 * and analytics views into `docs/screenshots/`.
 *
 * Usage:
 *   cd inclusion-analytics/frontend
 *   npx playwright test e2e/capture-screenshots.spec.ts --project="Desktop Chrome"
 */

const BASE_URL = process.env.PLAYWRIGHT_TEST_BASE_URL || "http://127.0.0.1:3000";
const SCREENSHOT_DIR = path.resolve(__dirname, "../../../docs/screenshots");

test.describe("Capture Recruiter Review Screenshots", () => {
  test.beforeAll(() => {
    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  });

  test("captures light, dark, and mobile dashboard views", async ({ page }) => {
    // Sign in with seeded synthetic Demo University Admin account
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(`${BASE_URL}/login`, { waitUntil: "networkidle" });

    // Light Mode Login screenshot
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "login-light.png"),
      fullPage: false,
    });

    await page.getByLabel(/email/i).first().fill("admin@demo.com");
    await page.getByLabel(/password/i).first().fill("DemoAdmin123!");
    await page.getByRole("button", { name: /^sign in$/i }).click();

    await page.waitForURL(new RegExp(`${BASE_URL}/dashboard`), { timeout: 15000 });
    await page.waitForLoadState("networkidle");
    // Wait for KPI cards & charts to finish hydrating instead of skeleton loaders
    await page.waitForSelector("text=/Pay disparity|Under-represented share/i", { timeout: 20000 });
    await page.waitForTimeout(1000);

    // Light Mode Desktop Dashboard
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "dashboard-light.png"),
      fullPage: false,
    });

    // Toggle to Deep Dark Mode and capture Desktop Dashboard
    const themeToggle = page.getByRole("button", { name: /switch to dark mode|toggle theme|dark/i }).first();
    if (await themeToggle.isVisible()) {
      await themeToggle.click();
      await page.waitForTimeout(300);
    } else {
      await page.evaluate(() => document.documentElement.classList.add("dark"));
    }

    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "dashboard-dark.png"),
      fullPage: false,
    });

    // Capture Mobile Viewport (390x844, light theme)
    await page.evaluate(() => document.documentElement.classList.remove("dark"));
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(300);

    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "dashboard-mobile.png"),
      fullPage: false,
    });
  });
});
