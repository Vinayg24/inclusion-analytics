import * as React from "react";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe, toHaveNoViolations } from "jest-axe";
import ExplainPage from "@/app/insights/explain/[employeeRef]/page";
import { useAuth } from "@/components/auth/auth-provider";
import { apiClient } from "@/lib/apiClient";
import { FIXTURE_EXPLANATION_EMP00142 } from "@/mocks/ml-fixtures";
import { ApiError } from "@/types/api";

expect.extend(toHaveNoViolations);

// Mock next/navigation
const mockPush = jest.fn();
let mockParams = { employeeRef: "EMP00142" };

jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: jest.fn(),
  }),
  usePathname: () => `/insights/explain/${mockParams.employeeRef}`,
  useParams: () => mockParams,
}));

// Mock auth provider
jest.mock("@/components/auth/auth-provider", () => ({
  useAuth: jest.fn(),
}));

// Mock apiClient
jest.mock("@/lib/apiClient", () => ({
  apiClient: jest.fn(),
}));

describe("ExplainPage (/insights/explain/[employeeRef])", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockParams = { employeeRef: "EMP00142" };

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
      if (endpoint === "/api/ml/explain/EMP00142") {
        return Promise.resolve(FIXTURE_EXPLANATION_EMP00142);
      }
      return Promise.reject(new ApiError(404, "NOT_FOUND", "Employee record not found."));
    });
  });

  it("renders header with pseudonymous ID, department, risk band, model metadata, and mandatory non-causal disclaimer", async () => {
    render(<ExplainPage />);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "EMP00142" })).toBeInTheDocument();
    });

    // Check Department & Job level
    expect(screen.getByText("Sales")).toBeInTheDocument();
    expect(screen.getByText("Associate")).toBeInTheDocument();

    // Check Risk band badge
    expect(screen.getByText(/High Risk \(52\.8%\)/i)).toBeInTheDocument();

    // Check Model metadata
    expect(screen.getByText(/model:/i)).toBeInTheDocument();
    expect(screen.getByText("attrition_platform")).toBeInTheDocument();

    // Check MANDATORY non-causal institutional advisory banner
    expect(screen.getByText(/institutional advisory:/i)).toBeInTheDocument();
    expect(
      screen.getByText(
        /does not prove cause and must not be used as the only basis for any employment decision/i
      )
    ).toBeInTheDocument();
  });

  it("renders In Plain Language panel with generated factor sentences and What Could Help conversation starters", async () => {
    render(<ExplainPage />);

    await waitFor(() => {
      expect(screen.getByText("In Plain Language")).toBeInTheDocument();
    });

    // Plain language sentences
    expect(
      screen.getByText(
        /compensation below the median for associate roles is associated with higher turnover probability/i
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /early organizational tenure \(1\.1 years\) correlates with higher career mobility/i
      )
    ).toBeInTheDocument();

    // What could help conversation starters
    expect(screen.getByText("What Could Help (Conversation Starters)")).toBeInTheDocument();
    expect(screen.getByText(/Market Benchmark Review/i)).toBeInTheDocument();
    expect(
      screen.getByText(/review current compensation alignment against recent institutional/i)
    ).toBeInTheDocument();
  });

  it("renders Compare to typical in department benchmarks without revealing other individuals", async () => {
    render(<ExplainPage />);

    await waitFor(() => {
      expect(screen.getByText(/compare to typical in sales/i)).toBeInTheDocument();
    });

    // Check benchmarks
    expect(screen.getByText("Salary vs Grade Median")).toBeInTheDocument();
    expect(screen.getByText("-$14,200")).toBeInTheDocument();
    expect(screen.getByText("$0 (Median)")).toBeInTheDocument();

    // Verify aggregate privacy notice
    expect(
      screen.getByText(
        /departmental median aggregates combine 5\+ individuals to ensure no single employee's data is identifiable/i
      )
    ).toBeInTheDocument();
  });

  it("provides Copy Link functionality and contains zero bulk export buttons", async () => {
    // Mock navigator.clipboard with Jest spy
    const mockWriteText = jest.fn().mockImplementation(() => Promise.resolve());
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: mockWriteText,
      },
      configurable: true,
      writable: true,
    });

    render(<ExplainPage />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /copy link/i })).toBeInTheDocument();
    });

    const copyBtn = screen.getByRole("button", { name: /copy link/i });
    fireEvent.click(copyBtn);

    expect(mockWriteText).toHaveBeenCalled();
    expect(screen.getByText("Link Copied")).toBeInTheDocument();

    // Verify STRICT PRIVACY REQUIREMENT: No CSV / Excel export button or bulk action exists
    expect(screen.queryByRole("button", { name: /export/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /download/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/download csv/i)).not.toBeInTheDocument();
  });

  it("renders friendly 404 page for unknown or other-tenant employee ref without revealing existence", async () => {
    mockParams = { employeeRef: "UNKNOWN_REF" };
    render(<ExplainPage />);

    await waitFor(() => {
      expect(screen.getByText("Employee Record Not Found")).toBeInTheDocument();
    });

    expect(
      screen.getByText(/does not exist in the active dataset snapshot for your institution/i)
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /back to risk insights/i })).toBeInTheDocument();
  });

  it("blocks Viewer role from accessing individual explanation with 403 Forbidden page", async () => {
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

    render(<ExplainPage />);

    // ProtectedRoute blocks Viewer
    await waitFor(() => {
      expect(screen.getByText(/you don't have access to this page/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/this section is restricted to/i)).toBeInTheDocument();
    expect(screen.queryByText("EMP00142")).not.toBeInTheDocument();
  });

  it("passes automated accessibility audit (jest-axe) in both light and dark themes", async () => {
    const { container, rerender } = render(
      <div className="bg-[#FFF0D5] text-[#1B2A3A]">
        <ExplainPage />
      </div>
    );

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "EMP00142" })).toBeInTheDocument();
    });

    let results = await axe(container);
    expect(results).toHaveNoViolations();

    // Dark theme
    rerender(
      <div className="dark bg-[#0A1B2C] text-[#EAF1F7]">
        <ExplainPage />
      </div>
    );
    results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
