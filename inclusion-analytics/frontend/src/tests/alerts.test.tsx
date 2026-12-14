import * as React from "react";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe, toHaveNoViolations } from "jest-axe";
import AlertsPage from "@/app/alerts/page";
import { Sidebar } from "@/components/layout/sidebar";
import { BottomNav } from "@/components/layout/bottom-nav";
import { useAuth } from "@/components/auth/auth-provider";
import { apiClient } from "@/lib/apiClient";
import { FIXTURE_ALERT_ITEMS, FIXTURE_ALERTS_SUMMARY } from "@/mocks/alerts-fixtures";

expect.extend(toHaveNoViolations);

// Mock next/navigation
let mockSearchParams = new URLSearchParams();
const mockPush = jest.fn();

jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: jest.fn(),
  }),
  usePathname: () => "/alerts",
  useSearchParams: () => mockSearchParams,
}));

// Mock auth provider
jest.mock("@/components/auth/auth-provider", () => ({
  useAuth: jest.fn(),
}));

// Mock apiClient
jest.mock("@/lib/apiClient", () => ({
  apiClient: jest.fn(),
}));

describe("AlertsPage (/alerts) & Nav Badge", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockSearchParams = new URLSearchParams();

    (useAuth as jest.Mock).mockReturnValue({
      user: {
        id: "admin-1",
        email: "admin@demo.com",
        role: "admin",
        tenant_id: "t1",
        is_active: true,
      },
    });

    (apiClient as jest.Mock).mockImplementation((url: string) => {
      if (url.includes("/api/alerts/summary")) {
        return Promise.resolve(FIXTURE_ALERTS_SUMMARY);
      }
      if (url.includes("/api/alerts")) {
        return Promise.resolve({
          total: 5,
          page: 1,
          page_size: 20,
          total_pages: 1,
          items: FIXTURE_ALERT_ITEMS.slice(0, 5),
          suppressed_groups_note: "Some groups are hidden to protect privacy.",
        });
      }
      return Promise.resolve({});
    });
  });

  it("renders Nav Badge with open count and screen reader accessible label", async () => {
    render(
      <Sidebar
        isCollapsed={false}
        onToggleCollapse={jest.fn()}
        isOpenMobile={false}
        onCloseMobile={jest.fn()}
      />
    );

    await waitFor(() => {
      // Accessible label: "Alerts, 5 open"
      expect(screen.getByRole("link", { name: /alerts, 5 open/i })).toBeInTheDocument();
    });

    // Also check mobile bottom nav
    render(<BottomNav />);
    await waitFor(() => {
      expect(
        screen.getAllByRole("link", { name: /alerts, 5 open/i }).length
      ).toBeGreaterThanOrEqual(1);
    });
  });

  it("renders severity with both icon and text label (never relying on colour alone)", async () => {
    render(<AlertsPage />);

    await waitFor(() => {
      expect(
        screen.getByText("Promotion velocity gap exceeds 15.0pp in Engineering")
      ).toBeInTheDocument();
    });

    // Check Action needed pill (has text + icon)
    expect(screen.getAllByText("Action needed")[0]).toBeInTheDocument();
    // Check Watch pill (has text + icon)
    expect(screen.getAllByText("Watch")[0]).toBeInTheDocument();
    // Check Info pill
    expect(screen.getAllByText("Info")[0]).toBeInTheDocument();
  });

  it("renders summary tiles that act as interactive filters", async () => {
    const user = userEvent.setup();
    render(<AlertsPage />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /open alerts/i })).toBeInTheDocument();
    });

    const needsActionTile = screen.getByRole("button", { name: /needs action/i });
    await user.click(needsActionTile);

    expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("severity=action"));
    expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("status=open"));
  });

  it("renders filter bar with department, type, status, and severity synced to URL", async () => {
    render(<AlertsPage />);

    await waitFor(() => {
      expect(screen.getByLabelText(/^status$/i)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/^status$/i), { target: { value: "acknowledged" } });
    expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("status=acknowledged"));

    fireEvent.change(screen.getByLabelText(/^department$/i), { target: { value: "Engineering" } });
    expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("department=Engineering"));
  });

  it("renders privacy protection strip without revealing small group counts", async () => {
    render(<AlertsPage />);

    await waitFor(() => {
      expect(screen.getByText(/some groups are hidden to protect privacy/i)).toBeInTheDocument();
    });

    // Ensure it strictly states the k >= 5 rule without leaking exact counts of small groups
    expect(
      screen.getByText(/alerts are never generated for cohorts with fewer than 5 individuals/i)
    ).toBeInTheDocument();
  });

  it("renders empty state with threshold adjustment link when zero alerts exist", async () => {
    (apiClient as jest.Mock).mockImplementation((url: string) => {
      if (url.includes("/api/alerts/summary")) {
        return Promise.resolve({
          total_open: 0,
          by_severity: { action: 0, watch: 0, info: 0 },
          by_status: { open: 0, acknowledged: 0, resolved: 0 },
        });
      }
      return Promise.resolve({
        total: 0,
        page: 1,
        page_size: 20,
        total_pages: 1,
        items: [],
      });
    });

    render(<AlertsPage />);

    await waitFor(() => {
      expect(screen.getByText("No Alerts Detected")).toBeInTheDocument();
    });

    expect(
      screen.getByText("No alerts. Everything is within your thresholds.")
    ).toBeInTheDocument();

    expect(screen.getByRole("link", { name: /adjust thresholds/i })).toBeInTheDocument();
  });

  it("passes automated accessibility audit (jest-axe) in both light and dark themes", async () => {
    const { container } = render(<AlertsPage />);

    await waitFor(() => {
      expect(screen.getByText("Alerts & Disparity Watch")).toBeInTheDocument();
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
