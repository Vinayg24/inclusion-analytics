import * as React from "react";
import { render, screen, waitFor, fireEvent, act } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import { ScenarioSimulator } from "@/components/scenarios/scenario-simulator";
import ScenariosPage from "@/app/scenarios/page";
import { FIXTURE_SIMULATION_RESPONSE } from "@/mocks/fixtures";

expect.extend(toHaveNoViolations);

if (typeof window !== "undefined") {
  window.HTMLElement.prototype.scrollIntoView = jest.fn();
}

// Mock next/navigation
let mockSearchParams = new URLSearchParams();
const mockPush = jest.fn();

jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: jest.fn(),
  }),
  usePathname: () => "/scenarios",
  useSearchParams: () => mockSearchParams,
}));

// Mock auth provider
jest.mock("@/components/auth/auth-provider", () => ({
  useAuth: () => ({
    user: { id: "user-1", email: "admin@test.edu", role: "admin", can_view_pay_gap: true },
    tenant: { id: "tenant-1", name: "Test University", settings: {} },
    token: "fake-token",
    isLoading: false,
  }),
}));

describe("Workforce Representation Scenario Simulator", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockSearchParams = new URLSearchParams();
    global.fetch = jest.fn();
    // Mock navigator.clipboard
    Object.assign(navigator, {
      clipboard: {
        writeText: jest.fn().mockImplementation(() => Promise.resolve()),
      },
    });
  });

  it("renders page header, disclaimer banner, and interactive intervention sliders", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => FIXTURE_SIMULATION_RESPONSE,
    });

    let container: HTMLElement;
    await act(async () => {
      const rendered = render(<ScenariosPage />);
      container = rendered.container;
    });

    // Check page header and permanent disclaimer banner
    expect(screen.getByText("Workforce Representation Scenario Simulator")).toBeInTheDocument();
    expect(screen.getByText("Illustrative scenario, not a forecast.")).toBeInTheDocument();
    expect(
      screen.getByText(/Projects mathematical cohort transitions given chosen parameter interventions/i)
    ).toBeInTheDocument();

    // Check control sliders
    expect(screen.getByLabelText("Close Promotion-Rate Gap")).toBeInTheDocument();
    expect(screen.getByLabelText("Shift Focal Attrition Rate")).toBeInTheDocument();
    expect(screen.getByLabelText("Target Hiring Mix")).toBeInTheDocument();
    expect(screen.getByLabelText("Projection Horizon")).toBeInTheDocument();

    // Wait for projection trajectory to load
    await waitFor(() => {
      expect(screen.getByText(/Female Representation Trajectory/i)).toBeInTheDocument();
    });

    // Accessibility check
    const results = await axe(container!);
    expect(results).toHaveNoViolations();
  });

  it("toggles between Chart and accessible Table views", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => FIXTURE_SIMULATION_RESPONSE,
    });

    await act(async () => {
      render(<ScenarioSimulator />);
    });

    await waitFor(() => {
      expect(screen.getByText(/Female Representation Trajectory/i)).toBeInTheDocument();
    });

    // Default view is chart
    const tableToggle = screen.getByRole("button", { name: /table/i });
    expect(tableToggle).toBeInTheDocument();

    // Toggle to Table view
    await act(async () => {
      fireEvent.click(tableToggle);
    });

    // High-contrast table should now be rendered
    expect(screen.getByRole("table", { name: /Yearly representation projections table/i })).toBeInTheDocument();
    expect(screen.getByText("Baseline Median")).toBeInTheDocument();
    expect(screen.getByText("Scenario Median")).toBeInTheDocument();
    expect(screen.getByText("Year 5")).toBeInTheDocument();
  });

  it("opens Assumptions Drawer upon clicking View Assumptions", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => FIXTURE_SIMULATION_RESPONSE,
    });

    await act(async () => {
      render(<ScenarioSimulator />);
    });

    await waitFor(() => {
      expect(screen.getByText("View Assumptions")).toBeInTheDocument();
    });

    const assumptionsBtn = screen.getByText("View Assumptions");
    await act(async () => {
      fireEvent.click(assumptionsBtn);
    });

    // Assumptions drawer content should appear
    expect(screen.getByText("Simulation Assumptions & Model")).toBeInTheDocument();
    expect(screen.getByText(/Estimated Baseline vs Scenario Annual Rates/i)).toBeInTheDocument();
    expect(screen.getByText(/What this simulator is NOT/i)).toBeInTheDocument();
  });

  it("copies scenario URL to clipboard when clicking Share Link", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => FIXTURE_SIMULATION_RESPONSE,
    });

    await act(async () => {
      render(<ScenarioSimulator />);
    });

    await waitFor(() => {
      expect(screen.getByLabelText("Share scenario as URL")).toBeInTheDocument();
    });

    const shareBtn = screen.getByLabelText("Share scenario as URL");
    await act(async () => {
      fireEvent.click(shareBtn);
    });

    expect(navigator.clipboard.writeText).toHaveBeenCalled();
    expect(screen.getByText("Copied!")).toBeInTheDocument();
  });

  it("pre-populates simulator parameters from URL query string", async () => {
    mockSearchParams = new URLSearchParams("promo=50&att=-2.5&hire=45&years=8");

    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => FIXTURE_SIMULATION_RESPONSE,
    });

    await act(async () => {
      render(<ScenarioSimulator />);
    });

    const promoSlider = screen.getByLabelText("Close Promotion-Rate Gap") as HTMLInputElement;
    expect(promoSlider.value).toBe("50");

    const attSlider = screen.getByLabelText("Shift Focal Attrition Rate") as HTMLInputElement;
    expect(attSlider.value).toBe("-2.5");

    const yearsSlider = screen.getByLabelText("Projection Horizon") as HTMLInputElement;
    expect(yearsSlider.value).toBe("8");
  });

  it("displays capability gated state for survey datasets without longitudinal tracking", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: async () => ({
        error: "SIMULATION_CAPABILITY_GATED",
        detail: "Dataset capabilities do not permit workforce simulation. Missing required longitudinal events.",
      }),
    });

    await act(async () => {
      render(<ScenarioSimulator />);
    });

    await waitFor(() => {
      expect(screen.getByText("Scenario Simulator Gated")).toBeInTheDocument();
    });

    expect(
      screen.getByText(/Scenario projection requires longitudinal promotion and departure event tracking/i)
    ).toBeInTheDocument();
  });
});
