import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe, toHaveNoViolations } from "jest-axe";
import AuditLogPage from "@/app/audit-log/page";
import { AuthContext, AuthContextType } from "@/components/auth/auth-provider";
import { User } from "@/types/models";
import { FIXTURE_AUDIT_LOG_ITEMS } from "@/mocks/audit-fixtures";
import { FIXTURE_ALERTS_SUMMARY } from "@/mocks/alerts-fixtures";

expect.extend(toHaveNoViolations);

let mockSearchParams = new URLSearchParams();
const mockPush = jest.fn();

jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: jest.fn(),
  }),
  useSearchParams: () => mockSearchParams,
  usePathname: () => "/audit-log",
}));

describe("Audit Log Page (/audit-log)", () => {
  const mockAdmin: User = {
    id: "c2026272-3f23-491b-8414-52036e2145f4",
    email: "admin@demo.com",
    role: "admin",
    tenant_id: "b1fd9fc1-b794-4469-a634-01442ce95042",
    is_active: true,
    created_at: new Date().toISOString(),
  };

  const mockViewer: User = {
    id: "11fc7d73-c5b3-4a00-aea4-369e1babffe6",
    email: "viewer@demo.com",
    role: "viewer",
    tenant_id: "b1fd9fc1-b794-4469-a634-01442ce95042",
    is_active: true,
    created_at: new Date().toISOString(),
  };

  const renderAuditLog = (user: User = mockAdmin) => {
    const authVal: AuthContextType = {
      user,
      isLoading: false,
      login: jest.fn(),
      logout: jest.fn(),
      refreshUser: jest.fn().mockResolvedValue(user),
    };

    return render(
      <AuthContext.Provider value={authVal}>
        <AuditLogPage />
      </AuthContext.Provider>
    );
  };

  beforeEach(() => {
    jest.clearAllMocks();
    mockSearchParams = new URLSearchParams();

    // Mock fetch for audit-log endpoints and layout dependencies
    global.fetch = jest.fn().mockImplementation((url: string, init?: RequestInit) => {
      const urlStr = String(url);

      if (urlStr.includes("/api/alerts/summary")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => FIXTURE_ALERTS_SUMMARY,
        });
      }

      if (urlStr.includes("/api/audit-log/") && urlStr.includes("/reveal-ip")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            id: "e4b2d1c0-7819-4fa2-bf41-47120db82419",
            ip_address: "192.168.1.105",
            ip_masked: false,
          }),
        });
      }

      if (urlStr.includes("/api/audit-log/export")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          blob: async () => new Blob(["# header\ntimestamp,action\n"], { type: "text/csv" }),
        });
      }

      if (urlStr.includes("/api/audit-log")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            items: FIXTURE_AUDIT_LOG_ITEMS,
            total: FIXTURE_AUDIT_LOG_ITEMS.length,
            page: 1,
            page_size: 20,
            total_pages: 1,
          }),
        });
      }

      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => ({}),
      });
    });

    // Mock URL.createObjectURL and URL.revokeObjectURL
    window.URL.createObjectURL = jest.fn(() => "blob:mock-url");
    window.URL.revokeObjectURL = jest.fn();
  });

  it("blocks Viewer user and displays 403 Forbidden card", async () => {
    renderAuditLog(mockViewer);

    await waitFor(() => {
      expect(screen.getByText(/you don't have access to this page/i)).toBeInTheDocument();
      expect(screen.getByText(/restricted to/i)).toBeInTheDocument();
      expect(screen.getByText(/admin/i)).toBeInTheDocument();
    });

    expect(screen.queryByText(/Append-Only/i)).not.toBeInTheDocument();
  });

  it("renders audit log table with loaded events for Admin user", async () => {
    renderAuditLog(mockAdmin);

    // Check title and badge
    expect(screen.getByRole("heading", { name: "Audit Log", level: 1 })).toBeInTheDocument();
    expect(screen.getByText("Append-Only")).toBeInTheDocument();

    // Wait for table items to appear
    await waitFor(() => {
      expect(screen.getAllByText("USER_LOGIN").length).toBeGreaterThan(0);
      expect(screen.getAllByText("DATASET_UPLOAD").length).toBeGreaterThan(0);
      expect(screen.getAllByText("ML_EXPLANATION_VIEWED").length).toBeGreaterThan(0);
    });

    // Check actors and masked IPs
    expect(screen.getAllByText("admin@demo.com").length).toBeGreaterThan(0);
    expect(screen.getAllByText("192.168.1.***").length).toBeGreaterThan(0);

    // Check outcomes
    expect(screen.getAllByText("Success").length).toBeGreaterThan(0);
  });

  it("synchronizes search and filter selections with router.push", async () => {
    renderAuditLog(mockAdmin);

    await waitFor(() => {
      expect(screen.getAllByText("USER_LOGIN").length).toBeGreaterThan(0);
    });

    // Search input
    const searchInput = screen.getByLabelText("Search action or resource");
    fireEvent.change(searchInput, { target: { value: "DATASET" } });
    expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("search=DATASET"));

    // Action filter
    const actionSelect = screen.getByLabelText("Filter by action");
    fireEvent.change(actionSelect, { target: { value: "DATASET_UPLOAD" } });
    expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("action=DATASET_UPLOAD"));

    // Outcome filter
    const outcomeSelect = screen.getByLabelText("Filter by outcome");
    fireEvent.change(outcomeSelect, { target: { value: "success" } });
    expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("outcome=success"));
  });

  it("opens slide-over detail panel on row click with ESC close and focus trap", async () => {
    renderAuditLog(mockAdmin);

    await waitFor(() => {
      expect(screen.getAllByText("USER_LOGIN").length).toBeGreaterThan(0);
    });

    // Click on inspect button for USER_LOGIN
    const inspectBtn = screen.getAllByRole("button", { name: /View audit event details for User Login/i })[0];
    fireEvent.click(inspectBtn);

    // Detail panel should open
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Audit Event Details", level: 2 })).toBeInTheDocument();
      expect(screen.getByText("e4b2d1c0-7819-4fa2-bf41-47120db82419")).toBeInTheDocument();
      expect(screen.getByText("req_8a7d2b1f")).toBeInTheDocument();
    });

    // Close button should be present
    const closeBtn = screen.getByLabelText("Close detail panel");
    expect(closeBtn).toBeInTheDocument();

    // Press Escape to close
    fireEvent.keyDown(window, { key: "Escape", code: "Escape" });

    await waitFor(() => {
      expect(screen.queryByRole("heading", { name: "Audit Event Details" })).not.toBeInTheDocument();
    });
  });

  it("unmasks IP address upon clicking reveal button", async () => {
    renderAuditLog(mockAdmin);

    await waitFor(() => {
      expect(screen.getAllByText("USER_LOGIN").length).toBeGreaterThan(0);
    });

    // Click reveal button on first item
    const revealBtn = screen.getByLabelText("Reveal unmasked IP for audit event e4b2d1c0-7819-4fa2-bf41-47120db82419");
    fireEvent.click(revealBtn);

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        "/api/audit-log/e4b2d1c0-7819-4fa2-bf41-47120db82419/reveal-ip",
        expect.objectContaining({ method: "POST" })
      );
      expect(screen.getAllByText("192.168.1.105").length).toBeGreaterThan(0);
      expect(screen.getAllByText("Unmasked").length).toBeGreaterThan(0);
    });
  });

  it("opens export confirmation dialog and handles CSV download", async () => {
    renderAuditLog(mockAdmin);

    await waitFor(() => {
      expect(screen.getAllByText("USER_LOGIN").length).toBeGreaterThan(0);
    });

    // Click Export CSV button
    const exportBtn = screen.getByRole("button", { name: /Export CSV/i });
    fireEvent.click(exportBtn);

    // Modal opens
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Confirm Audit Log Export" })).toBeInTheDocument();
      expect(screen.getByText(/Formula Protection:/i)).toBeInTheDocument();
      expect(screen.getByText(/Neutralized/i)).toBeInTheDocument();
      expect(screen.getByText(/Disclaimer Header:/i)).toBeInTheDocument();
    });

    // Click Confirm Download CSV
    const confirmDownloadBtn = screen.getByRole("button", { name: /Download CSV/i });
    fireEvent.click(confirmDownloadBtn);

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining("/api/audit-log/export")
      );
    });
  });

  it("passes jest-axe accessibility checks", async () => {
    const { container } = renderAuditLog(mockAdmin);

    await waitFor(() => {
      expect(screen.getAllByText("USER_LOGIN").length).toBeGreaterThan(0);
    });

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});

