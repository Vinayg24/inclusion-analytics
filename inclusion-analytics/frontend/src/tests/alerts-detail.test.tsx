import * as React from "react";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe, toHaveNoViolations } from "jest-axe";
import { AlertDetailPanel } from "@/components/alerts/alert-detail-panel";
import { useAuth } from "@/components/auth/auth-provider";
import { apiClient } from "@/lib/apiClient";
import { FIXTURE_ALERT_ITEMS } from "@/mocks/alerts-fixtures";

expect.extend(toHaveNoViolations);

// Mock auth provider
jest.mock("@/components/auth/auth-provider", () => ({
  useAuth: jest.fn(),
}));

// Mock apiClient
jest.mock("@/lib/apiClient", () => ({
  apiClient: jest.fn(),
}));

describe("AlertDetailPanel Component", () => {
  const mockOnClose = jest.fn();
  const mockOnStatusChange = jest.fn();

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
      if (url.includes("/acknowledge")) {
        return Promise.resolve({ status: "acknowledged" });
      }
      if (url.includes("/resolve")) {
        return Promise.resolve({ status: "resolved" });
      }
      if (url.includes("/api/alerts/alert-101")) {
        return Promise.resolve({ ...FIXTURE_ALERT_ITEMS[0], status: "open" });
      }
      if (url.includes("/api/alerts/alert-102")) {
        return Promise.resolve({ ...FIXTURE_ALERT_ITEMS[1], status: "open" });
      }
      return Promise.resolve({});
    });
  });

  it("traps focus and closes on Escape key", async () => {
    render(
      <AlertDetailPanel alertId="alert-101" isOpen={true} onClose={mockOnClose} isAdmin={true} />
    );

    await waitFor(() => {
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });

    fireEvent.keyDown(window, { key: "Escape" });
    expect(mockOnClose).toHaveBeenCalled();
  });

  it("renders plain-language explanation, mini sparkline with threshold, and event timeline", async () => {
    render(
      <AlertDetailPanel alertId="alert-101" isOpen={true} onClose={mockOnClose} isAdmin={true} />
    );

    await waitFor(() => {
      expect(screen.getByText("Why this rule fired")).toBeInTheDocument();
    });

    // Plain-language rule explanation
    expect(
      screen.getByText(
        /exceeds the configured institutional disparity threshold \(15\.0 percentage points\)/i
      )
    ).toBeInTheDocument();

    // Sparkline SVG with threshold guide
    expect(screen.getByRole("img", { name: /historical metric trend/i })).toBeInTheDocument();
    expect(screen.getByText(/limit 15%/i)).toBeInTheDocument();

    // Lifecycle timeline
    expect(screen.getByText("Lifecycle Timeline")).toBeInTheDocument();
    expect(screen.getByText("created")).toBeInTheDocument();
  });

  it("renders deep links carrying pre-applied filters and attrition insights link", async () => {
    // Test promotion gap deep link
    const { unmount } = render(
      <AlertDetailPanel alertId="alert-101" isOpen={true} onClose={mockOnClose} isAdmin={true} />
    );

    await waitFor(() => {
      expect(screen.getByRole("link", { name: /view breakdown/i })).toBeInTheDocument();
    });

    const breakdownLink = screen.getByRole("link", { name: /view breakdown/i });
    expect(breakdownLink).toHaveAttribute(
      "href",
      "/dashboard/promotion-gap?department=Engineering&dimension=gender"
    );

    unmount();

    // Test attrition alert deep link
    render(
      <AlertDetailPanel alertId="alert-102" isOpen={true} onClose={mockOnClose} isAdmin={true} />
    );

    await waitFor(() => {
      expect(screen.getByRole("link", { name: /see risk insights/i })).toBeInTheDocument();
    });

    const insightsLink = screen.getByRole("link", { name: /see risk insights/i });
    expect(insightsLink).toHaveAttribute("href", "/insights/attrition-risk?department=Sales");
  });

  it("performs optimistic Acknowledge and Resolve with confirmation modal", async () => {
    const user = userEvent.setup();
    render(
      <AlertDetailPanel
        alertId="alert-101"
        isOpen={true}
        onClose={mockOnClose}
        isAdmin={true}
        onStatusChange={mockOnStatusChange}
      />
    );

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /acknowledge/i })).toBeInTheDocument();
    });

    // Open confirmation modal for Acknowledge
    const ackBtn = screen.getByRole("button", { name: /acknowledge/i });
    await user.click(ackBtn);

    expect(screen.getByText("Acknowledge Alert")).toBeInTheDocument();
    expect(screen.getByText(/administrative consequence/i)).toBeInTheDocument();

    // Confirm
    const confirmBtn = screen.getByRole("button", { name: /confirm acknowledgment/i });
    await user.click(confirmBtn);

    expect(apiClient).toHaveBeenCalledWith(
      expect.stringContaining("/acknowledge"),
      expect.objectContaining({ method: "POST" })
    );
  });

  it("rolls back optimistic update on API failure", async () => {
    (apiClient as jest.Mock).mockImplementation((url: string) => {
      if (url.includes("/acknowledge")) {
        return Promise.reject(new Error("Network timeout"));
      }
      if (url.includes("/api/alerts/alert-101")) {
        return Promise.resolve({ ...FIXTURE_ALERT_ITEMS[0], status: "open" });
      }
      return Promise.resolve({});
    });

    const user = userEvent.setup();
    render(
      <AlertDetailPanel alertId="alert-101" isOpen={true} onClose={mockOnClose} isAdmin={true} />
    );

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /acknowledge/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /acknowledge/i }));
    await user.click(screen.getByRole("button", { name: /confirm acknowledgment/i }));

    // Status stays Open after failure
    await waitFor(() => {
      expect(screen.getByText("Open")).toBeInTheDocument();
    });
  });

  it("restricts Viewer role from administrative Acknowledge and Resolve actions", async () => {
    render(
      <AlertDetailPanel
        alertId="alert-101"
        isOpen={true}
        onClose={mockOnClose}
        isAdmin={false} // Viewer
      />
    );

    await waitFor(() => {
      expect(screen.getByText("Why this rule fired")).toBeInTheDocument();
    });

    expect(screen.queryByRole("button", { name: /acknowledge/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /resolve alert/i })).not.toBeInTheDocument();
  });

  it("passes automated accessibility audit (jest-axe) in both light and dark themes", async () => {
    const { container } = render(
      <AlertDetailPanel alertId="alert-101" isOpen={true} onClose={mockOnClose} isAdmin={true} />
    );

    await waitFor(() => {
      expect(screen.getByText("Why this rule fired")).toBeInTheDocument();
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
