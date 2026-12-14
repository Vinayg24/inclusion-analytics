import * as React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe, toHaveNoViolations } from "jest-axe";
import AttritionRiskPage from "@/app/insights/attrition-risk/page";
import { useAuth } from "@/components/auth/auth-provider";
import { apiClient } from "@/lib/apiClient";
import {
  FIXTURE_GLOBAL_IMPORTANCE,
  FIXTURE_PREDICTIONS,
  FIXTURE_RISK_SUMMARY,
} from "@/mocks/ml-fixtures";

expect.extend(toHaveNoViolations);

// Mock next/navigation
const mockPush = jest.fn();
jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: jest.fn(),
  }),
  usePathname: () => "/insights/attrition-risk",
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

describe("AttritionRiskPage (/insights/attrition-risk)", () => {
  beforeEach(() => {
    jest.clearAllMocks();

    // Default mock: Admin user
    (useAuth as jest.Mock).mockReturnValue({
      user: {
        id: "admin-1",
        email: "admin@demo.com",
        role: "admin",
        tenant_id: "t1",
        is_active: true,
      },
      isLoading: false,
    });

    // Default API mock implementation
    (apiClient as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === "/api/ml/risk-summary") {
        return Promise.resolve(FIXTURE_RISK_SUMMARY);
      }
      if (endpoint === "/api/ml/importance/global") {
        return Promise.resolve(FIXTURE_GLOBAL_IMPORTANCE);
      }
      if (endpoint === "/api/ml/predictions") {
        return Promise.resolve(FIXTURE_PREDICTIONS);
      }
      return Promise.reject(new Error("Unknown endpoint"));
    });
  });

  it("renders poster-mode Hero band with headline from data and yellow accent line", async () => {
    render(<AttritionRiskPage />);

    // Wait for content to load
    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /staff members may need support/i })
      ).toBeInTheDocument();
    });

    // Check subline
    expect(screen.getByText(/a decision-support tool, not a decision/i)).toBeInTheDocument();
  });

  it("renders department risk stacked bars and strictly enforces privacy suppression", async () => {
    render(<AttritionRiskPage />);

    await waitFor(() => {
      expect(screen.getByText("Turnover Risk Profile by Department")).toBeInTheDocument();
    });

    // Check published departments have headcount rendered
    expect(screen.getAllByText("Engineering").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/420 staff/i)).toBeInTheDocument();

    // Check suppressed departments show hatched "Hidden (fewer than 5 people)" label
    expect(screen.getAllByText("Executive Office").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText("Legal & Compliance").length).toBeGreaterThanOrEqual(1);
    const hiddenLabels = screen.getAllByText(/hidden \(fewer than 5 people\)/i);
    expect(hiddenLabels.length).toBeGreaterThanOrEqual(2);

    // Verify Legend contains text + icons (not colour only)
    expect(screen.getAllByText(/Low Risk \(< 20%\)/i)[0]).toBeInTheDocument();
    expect(screen.getAllByText(/Medium Risk \(20–45%\)/i)[0]).toBeInTheDocument();
    expect(screen.getAllByText(/High Risk \(≥ 45%\)/i)[0]).toBeInTheDocument();
  });

  it("renders global importance chart with plain-language labels and popover explanation", async () => {
    const user = userEvent.setup();
    render(<AttritionRiskPage />);

    await waitFor(() => {
      expect(
        screen.getByText("Key Drivers of Turnover Across the Institution")
      ).toBeInTheDocument();
    });

    // Verify top plain language feature label
    expect(screen.getByText("Salary vs Job-Level Median")).toBeInTheDocument();
    expect(screen.getByText(/Lower relative compensation is associated/i)).toBeInTheDocument();

    // Test info popover trigger
    const popoverBtn = screen.getByRole("button", { name: /explain global feature importance/i });
    await user.click(popoverBtn);

    expect(screen.getByText(/average influence across all employees/i)).toBeInTheDocument();
  });

  it("renders employee risk registry for Admin with filters and explain deep-links", async () => {
    render(<AttritionRiskPage />);

    await waitFor(() => {
      expect(screen.getByText("Staff Retention Registry")).toBeInTheDocument();
    });

    // Verify pseudonymous employee ref rendered, never real names or protected attributes
    expect(screen.getAllByText("EMP00142")[0]).toBeInTheDocument();
    expect(screen.getAllByText("EMP00215")[0]).toBeInTheDocument();

    // Verify filter dropdowns exist
    expect(screen.getByLabelText(/department:/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/risk level:/i)).toBeInTheDocument();

    // Verify link to individual breakdown exists
    const links = screen.getAllByRole("link", {
      name: /view attribution breakdown for emp00142/i,
    });
    expect(links[0]).toHaveAttribute("href", "/insights/explain/EMP00142");
  });

  it("blocks Viewer role from individual employee table and shows calm aggregate notice", async () => {
    // Switch to Viewer role
    (useAuth as jest.Mock).mockReturnValue({
      user: {
        id: "viewer-1",
        email: "viewer@demo.com",
        role: "viewer",
        tenant_id: "t1",
        is_active: true,
      },
      isLoading: false,
    });

    render(<AttritionRiskPage />);

    await waitFor(() => {
      expect(screen.getByText(/institutional aggregate mode/i)).toBeInTheDocument();
    });

    // Individual employee table should NOT be rendered for Viewer
    expect(screen.queryByText("EMP00142")).not.toBeInTheDocument();
    expect(
      screen.getByText(
        /individual staff turnover predictions are restricted to administrative officers/i
      )
    ).toBeInTheDocument();
  });

  it("handles model unavailable graceful degradation state", async () => {
    (apiClient as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === "/api/ml/risk-summary") {
        return Promise.resolve({ ...FIXTURE_RISK_SUMMARY, state: "model_unavailable" });
      }
      if (endpoint === "/api/ml/importance/global") {
        return Promise.resolve(FIXTURE_GLOBAL_IMPORTANCE);
      }
      return Promise.resolve(FIXTURE_PREDICTIONS);
    });

    render(<AttritionRiskPage />);

    await waitFor(() => {
      expect(screen.getByText(/retention risk model currently unavailable/i)).toBeInTheDocument();
    });
  });

  it("renders honest not-supported banner when viewing public survey datasets", async () => {
    (apiClient as jest.Mock).mockImplementation((endpoint: string) => {
      if (endpoint === "/api/datasets/profile") {
        return Promise.resolve({
          data_nature: "public_survey",
          data_provenance: "public_survey",
          capabilities: { can_run_ml: false },
          supported_metrics: ["representation", "pay_gap"],
          unsupported_metrics: ["attrition", "promotion_gap"],
        });
      }
      return Promise.resolve(null);
    });

    render(<AttritionRiskPage />);

    await waitFor(() => {
      expect(screen.getByText(/Not Supported by This Data/i)).toBeInTheDocument();
    });
  });

  it("passes automated accessibility audit (jest-axe) in both light and dark themes", async () => {
    const { container, rerender } = render(
      <div className="bg-[#FFF0D5] text-[#1B2A3A]">
        <AttritionRiskPage />
      </div>
    );

    await waitFor(() => {
      expect(screen.getByText(/staff members may need support/i)).toBeInTheDocument();
    });

    let results = await axe(container);
    expect(results).toHaveNoViolations();

    // Dark theme
    rerender(
      <div className="dark bg-[#0A1B2C] text-[#EAF1F7]">
        <AttritionRiskPage />
      </div>
    );
    results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
