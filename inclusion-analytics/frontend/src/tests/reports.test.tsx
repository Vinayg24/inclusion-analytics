import * as React from "react";
import { render, screen, waitFor, fireEvent, act } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import ReportsPage from "@/app/reports/page";
import { ReportsManager } from "@/components/reports/reports-manager";
import { FIXTURE_REPORTS_LIST, FIXTURE_REPORT_SCHEDULE } from "@/mocks/fixtures";

expect.extend(toHaveNoViolations);

if (typeof window !== "undefined") {
  window.HTMLElement.prototype.scrollIntoView = jest.fn();
}

jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
  }),
  usePathname: () => "/reports",
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("@/components/auth/auth-provider", () => ({
  useAuth: () => ({
    user: { id: "user-1", email: "admin@test.edu", role: "admin", can_view_pay_gap: true },
    tenant: { id: "tenant-1", name: "Test University", settings: {} },
    token: "fake-token",
    isLoading: false,
  }),
}));

describe("Inclusion Reports Page & Manager", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    global.fetch = jest.fn();
  });

  it("renders form, aggregate notice, history table, download buttons, and passes axe accessibility", async () => {
    (global.fetch as jest.Mock).mockImplementation((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/api/reports/schedule")) {
        return Promise.resolve({ ok: true, json: async () => FIXTURE_REPORT_SCHEDULE });
      }
      if (url.includes("/api/reports")) {
        return Promise.resolve({ ok: true, json: async () => FIXTURE_REPORTS_LIST });
      }
      return Promise.resolve({ ok: true, json: async () => ({ open_count: 0 }) });
    });

    let container: HTMLElement;
    await act(async () => {
      const rendered = render(<ReportsPage />);
      container = rendered.container;
    });

    expect(screen.getByText(/Executive Inclusion Reports/i)).toBeInTheDocument();
    expect(screen.getByText(/Aggregate Data Only — Zero Individual Records Included/i)).toBeInTheDocument();
    expect(screen.getByLabelText("Reporting Period Label")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Generate Report/i })).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("FY 2024 Q4 Review")).toBeInTheDocument();
    });

    expect(screen.getByLabelText(/Download PDF report for FY 2024 Q4 Review/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Download DOCX report for FY 2024 Q4 Review/i)).toBeInTheDocument();

    const results = await axe(container!);
    expect(results).toHaveNoViolations();
  });

  it("renders empty state when no past reports exist", async () => {
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ items: [], total: 0, retention_months: 12 }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => FIXTURE_REPORT_SCHEDULE,
      });

    await act(async () => {
      render(<ReportsManager />);
    });

    await waitFor(() => {
      expect(screen.getByText("No Inclusion Reports generated yet")).toBeInTheDocument();
    });
  });

  it("renders error state cleanly when fetching history fails", async () => {
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: false,
        status: 500,
        json: async () => ({ detail: "Database unavailable" }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => FIXTURE_REPORT_SCHEDULE,
      });

    await act(async () => {
      render(<ReportsManager />);
    });

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Database unavailable");
    });
  });

  it("submits report generation request and updates job status card", async () => {
    const newJob = {
      ...FIXTURE_REPORTS_LIST.items[0],
      id: "job-new-123",
      period_label: "FY 2026 Q1 Check",
      status: "succeeded",
    };

    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({ ok: true, json: async () => FIXTURE_REPORTS_LIST })
      .mockResolvedValueOnce({ ok: true, json: async () => FIXTURE_REPORT_SCHEDULE })
      .mockResolvedValueOnce({ ok: true, status: 202, json: async () => newJob })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ ...FIXTURE_REPORTS_LIST, items: [newJob] }) })
      .mockResolvedValueOnce({ ok: true, json: async () => FIXTURE_REPORT_SCHEDULE });

    await act(async () => {
      render(<ReportsManager />);
    });

    await waitFor(() => {
      expect(screen.getByLabelText("Reporting Period Label")).toBeInTheDocument();
    });

    const input = screen.getByLabelText("Reporting Period Label");
    fireEvent.change(input, { target: { value: "FY 2026 Q1 Check" } });

    const submitBtn = screen.getByRole("button", { name: /Generate Report/i });
    await act(async () => {
      fireEvent.click(submitBtn);
    });

    await waitFor(() => {
      expect(screen.getByText(/Latest Report Job: FY 2026 Q1 Check/i)).toBeInTheDocument();
    });
  });
});
