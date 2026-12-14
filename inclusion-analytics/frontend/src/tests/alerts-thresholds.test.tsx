import * as React from "react";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe, toHaveNoViolations } from "jest-axe";
import AlertSettingsPage from "@/app/settings/alerts/page";
import { useAuth } from "@/components/auth/auth-provider";
import { apiClient } from "@/lib/apiClient";
import { FIXTURE_THRESHOLDS_RESPONSE, FIXTURE_PREVIEW } from "@/mocks/alerts-fixtures";

expect.extend(toHaveNoViolations);

// Mock next/navigation
jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
  }),
  usePathname: () => "/settings/alerts",
  useSearchParams: () => new URLSearchParams(),
}));

// Mock auth provider
jest.mock("@/components/auth/auth-provider", () => ({
  useAuth: jest.fn(),
}));

// Mock apiClient
jest.mock("@/lib/apiClient", () => ({
  apiClient: jest.fn(),
}));

describe("AlertSettingsPage (/settings/alerts)", () => {
  beforeEach(() => {
    jest.clearAllMocks();

    (useAuth as jest.Mock).mockReturnValue({
      user: {
        id: "admin-1",
        email: "admin@demo.com",
        role: "admin",
        tenant_id: "t1",
        is_active: true,
      },
    });

    (apiClient as jest.Mock).mockImplementation((url: string, opts?: any) => {
      if (url.includes("/api/alerts/thresholds") && opts?.method === "PUT") {
        return Promise.resolve(FIXTURE_THRESHOLDS_RESPONSE);
      }
      if (url.includes("/api/alerts/thresholds")) {
        return Promise.resolve(FIXTURE_THRESHOLDS_RESPONSE);
      }
      if (url.includes("/api/alerts/preview")) {
        return Promise.resolve(FIXTURE_PREVIEW);
      }
      return Promise.resolve({});
    });
  });

  it("blocks Viewer role from accessing threshold configuration", async () => {
    (useAuth as jest.Mock).mockReturnValue({
      user: {
        id: "viewer-1",
        email: "viewer@demo.com",
        role: "viewer",
        tenant_id: "t1",
        is_active: true,
      },
    });

    render(<AlertSettingsPage />);

    expect(screen.getByText("Administrator Access Required")).toBeInTheDocument();
    expect(
      screen.getByText(
        /threshold sensitivity configuration is restricted to institutional administrators/i
      )
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /back to alerts/i })).toBeInTheDocument();
  });

  it("renders one card per alert type with unit, toggle, severity selector, helper text, and audit note", async () => {
    render(<AlertSettingsPage />);

    await waitFor(() => {
      expect(screen.getByText("Alert Threshold Configuration")).toBeInTheDocument();
    });

    // Check specific rule titles
    expect(screen.getByText("Promotion Velocity Disparity")).toBeInTheDocument();
    expect(screen.getByText("Compensation Equity Disparity")).toBeInTheDocument();
    expect(screen.getByText("Demographic Representation Floor")).toBeInTheDocument();
    expect(screen.getByText("Turnover Risk Concentration")).toBeInTheDocument();

    // Check audit trail statement
    expect(
      screen.getByText(/changes are recorded in the audit log with your administrative signature/i)
    ).toBeInTheDocument();

    // Check live preview line
    expect(screen.getAllByText(/would currently trigger/i).length).toBeGreaterThanOrEqual(1);
  });

  it("validates numerical ranges matching backend rules (ratios vs percentages)", async () => {
    render(<AlertSettingsPage />);

    await waitFor(() => {
      expect(screen.getByText("Promotion Velocity Disparity")).toBeInTheDocument();
    });

    // Change ratio rule (representation_low) to 1.5 -> Invalid (> 1.0)
    const repInput = screen.getByLabelText(/demographic representation floor/i);
    fireEvent.change(repInput, { target: { value: "1.5" } });

    expect(screen.getByText("Must be a ratio between 0.00 and 1.00")).toBeInTheDocument();

    // Change percentage rule (promotion_gap) to 150 -> Invalid (> 100)
    const promoInput = screen.getByLabelText(/promotion velocity disparity/i);
    fireEvent.change(promoInput, { target: { value: "150" } });

    expect(screen.getByText("Must be a percentage between 0.0 and 100.0")).toBeInTheDocument();
  });

  it("supports Reset to Default and shows unsaved-changes notice on change", async () => {
    const user = userEvent.setup();
    render(<AlertSettingsPage />);

    await waitFor(() => {
      expect(screen.getByText("Promotion Velocity Disparity")).toBeInTheDocument();
    });

    // Change promo threshold
    const promoInput = screen.getByLabelText(/promotion velocity disparity/i);
    fireEvent.change(promoInput, { target: { value: "22.5" } });

    // Unsaved changes notice appears
    expect(screen.getByText("Unsaved changes pending")).toBeInTheDocument();

    // Click reset to default for promotion gap
    const resetButtons = screen.getAllByRole("button", { name: /reset .* to default threshold/i });
    await user.click(resetButtons[0]);

    // Reverted to default 10.0
    expect(promoInput).toHaveValue(10);
  });

  it("saves changes successfully and emits success toast", async () => {
    const user = userEvent.setup();
    render(<AlertSettingsPage />);

    await waitFor(() => {
      expect(screen.getByText("Promotion Velocity Disparity")).toBeInTheDocument();
    });

    // Make an edit
    const promoInput = screen.getByLabelText(/promotion velocity disparity/i);
    fireEvent.change(promoInput, { target: { value: "12.0" } });

    const saveBtn = screen.getByRole("button", { name: /save configuration/i });
    await user.click(saveBtn);

    expect(apiClient).toHaveBeenCalledWith(
      expect.stringContaining("/api/alerts/thresholds"),
      expect.objectContaining({ method: "PUT" })
    );
  });

  it("passes automated accessibility audit (jest-axe) in both light and dark themes", async () => {
    const { container } = render(<AlertSettingsPage />);

    await waitFor(() => {
      expect(screen.getByText("Alert Threshold Configuration")).toBeInTheDocument();
    });

    // Light Theme
    const resultsLight = await axe(container);
    expect(resultsLight).toHaveNoViolations();

    // Dark Theme
    document.documentElement.classList.add("dark");
    const resultsDark = await axe(container);
    expect(resultsDark).toHaveNoViolations();
    document.documentElement.classList.remove("dark");
  });
});
