import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import UploadPage from "@/app/upload/page";
import { AuthContext, AuthContextType } from "@/components/auth/auth-provider";
import { User } from "@/types/models";

// Mock next/navigation
const mockPush = jest.fn();
jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush, replace: jest.fn() }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/upload",
}));

// Mock URL.createObjectURL and revokeObjectURL
global.URL.createObjectURL = jest.fn(() => "blob:mock-url");
global.URL.revokeObjectURL = jest.fn();

describe("Dataset Ingestion & Upload Flow (/upload)", () => {
  const mockAdminUser: User = {
    id: "admin-1",
    email: "admin@demo.com",
    role: "admin",
    tenant_id: "tenant-1",
    is_active: true,
    created_at: new Date().toISOString(),
  };

  const mockViewerUser: User = {
    id: "viewer-1",
    email: "viewer@demo.com",
    role: "viewer",
    tenant_id: "tenant-1",
    is_active: true,
    created_at: new Date().toISOString(),
  };

  const renderUploadPage = (user: User = mockAdminUser) => {
    const authContextValue: AuthContextType = {
      user,
      isLoading: false,
      login: jest.fn(),
      logout: jest.fn(),
      refreshUser: jest.fn().mockResolvedValue(user),
    };

    return render(
      <AuthContext.Provider value={authContextValue}>
        <UploadPage />
      </AuthContext.Provider>
    );
  };

  beforeEach(() => {
    jest.clearAllMocks();
    // Default fetch mock for history
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes("/api/privacy/consent")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            has_consent: true,
            requires_prompt: false,
          }),
        });
      }
      if (url.includes("/api/datasets/upload")) {
        return Promise.resolve({
          ok: true,
          status: 201,
          json: async () => ({
            id: "ds-new",
            filename: "test.csv",
            status: "completed",
            row_count: 1500,
            departments_count: 6,
            columns_count: 10,
            suppressed_cohorts: 1,
          }),
        });
      }
      // GET /api/datasets
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => ({
          items: [
            {
              id: "ds-1",
              filename: "baseline_data.csv",
              uploaded_by: "admin@demo.com",
              uploaded_at: "2026-11-12T18:00:00Z",
              status: "completed",
              row_count: 1500,
              error_report: null,
            },
          ],
          total: 1,
        }),
      });
    });
  });

  describe("Step 1: Prepare", () => {
    it("renders column guide collapsible table and downloads sample template", () => {
      renderUploadPage();

      expect(screen.getByText(/1\. Prepare Your Data/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /download template/i })).toBeInTheDocument();

      // Toggle column specification guide
      const toggleGuideBtn = screen.getByText(/column specification guide/i);
      fireEvent.click(toggleGuideBtn);

      expect(screen.getByText("employee_id")).toBeInTheDocument();
      expect(screen.getByText("department")).toBeInTheDocument();
      expect(screen.getByText("tenure")).toBeInTheDocument();
    });

    it("advances to Step 2 when clicking Continue to Upload", () => {
      renderUploadPage();

      const continueBtn = screen.getByRole("button", { name: /continue to upload/i });
      fireEvent.click(continueBtn);

      expect(screen.getByText(/2\. Select & Ingest File/i)).toBeInTheDocument();
      expect(screen.getByText(/drag and drop your dataset here/i)).toBeInTheDocument();
    });
  });

  describe("Step 2: Upload & Client Validations", () => {
    beforeEach(() => {
      renderUploadPage();
      fireEvent.click(screen.getByRole("button", { name: /continue to upload/i }));
    });

    it("rejects wrong file types with a specific error message", async () => {
      const dropzone = screen.getByLabelText(/upload dataset dropzone/i);
      const invalidFile = new File(["dummy content"], "employees.pdf", {
        type: "application/pdf",
      });

      fireEvent.drop(dropzone, {
        dataTransfer: { files: [invalidFile] },
      });

      await waitFor(() => {
        expect(
          screen.getByText("Invalid file type. Please upload a .csv or .xlsx file.")
        ).toBeInTheDocument();
      });
    });

    it("rejects files exceeding 10 MB with a specific human-readable message", async () => {
      const dropzone = screen.getByLabelText(/upload dataset dropzone/i);
      const oversizeBytes = 14 * 1024 * 1024;
      const bigFile = new File([new Uint8Array(oversizeBytes)], "massive_dataset.csv", {
        type: "text/csv",
      });

      fireEvent.drop(dropzone, {
        dataTransfer: { files: [bigFile] },
      });

      await waitFor(() => {
        expect(screen.getByText("This file is 14.0 MB. The limit is 10 MB.")).toBeInTheDocument();
      });
    });

    it("accepts a valid CSV file via drag and drop and displays file name and size", async () => {
      const dropzone = screen.getByLabelText(/upload dataset dropzone/i);
      const validFile = new File(["id,dept\n1,Eng"], "valid_employees.csv", {
        type: "text/csv",
      });

      fireEvent.drop(dropzone, {
        dataTransfer: { files: [validFile] },
      });

      await waitFor(() => {
        expect(screen.getByText("valid_employees.csv")).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /upload & process/i })).toBeInTheDocument();
      });
    });

    it("triggers file picker via keyboard Enter on the drop zone", () => {
      const dropzone = screen.getByLabelText(/upload dataset dropzone/i);
      const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
      const clickSpy = jest.spyOn(fileInput, "click");

      fireEvent.keyDown(dropzone, { key: "Enter", code: "Enter" });
      expect(clickSpy).toHaveBeenCalled();
    });
  });

  describe("Step 3: Result (Success & Failure)", () => {
    it("renders success summary when ingestion succeeds", async () => {
      renderUploadPage();
      fireEvent.click(screen.getByRole("button", { name: /continue to upload/i }));

      const dropzone = screen.getByLabelText(/upload dataset dropzone/i);
      const validFile = new File(["employee_id,dept\nEMP-1,Eng"], "good_records.csv", {
        type: "text/csv",
      });

      fireEvent.drop(dropzone, {
        dataTransfer: { files: [validFile] },
      });

      const uploadBtn = await screen.findByRole("button", { name: /upload & process/i });
      fireEvent.click(uploadBtn);

      await waitFor(
        () => {
          expect(
            screen.getByRole("heading", { name: /ingestion completed successfully/i })
          ).toBeInTheDocument();
          expect(screen.getAllByText(/1,500/).length).toBeGreaterThanOrEqual(1);
          expect(screen.getByRole("button", { name: /upload another file/i })).toBeInTheDocument();
        },
        { timeout: 3000 }
      );
    });

    it("renders plain-language failure summary and filters errors by column", async () => {
      (global.fetch as jest.Mock).mockImplementation((url: string) => {
        if (url.includes("/api/datasets/upload")) {
          return Promise.resolve({
            ok: false,
            status: 422,
            json: async () => ({
              status: "failed",
              error_report: {
                message: "42 problems found in 3 columns. Nothing was imported.",
                error_count: 42,
                errors: [
                  {
                    row: 18,
                    column: "tenure",
                    message: "'Tenure' must be a number, found 'five'",
                  },
                  {
                    row: 24,
                    column: "gender",
                    message: "'Gender' value 'Unknown' is not recognized.",
                  },
                ],
              },
            }),
          });
        }
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({ items: [], total: 0 }),
        });
      });

      renderUploadPage();
      fireEvent.click(screen.getByRole("button", { name: /continue to upload/i }));

      const dropzone = screen.getByLabelText(/upload dataset dropzone/i);
      const invalidFile = new File(["employee_id,tenure\nEMP-1,five"], "invalid_records.csv", {
        type: "text/csv",
      });

      fireEvent.drop(dropzone, {
        dataTransfer: { files: [invalidFile] },
      });

      const uploadBtn = await screen.findByRole("button", { name: /upload & process/i });
      fireEvent.click(uploadBtn);

      await waitFor(
        () => {
          expect(screen.getByRole("heading", { name: /dataset rejected/i })).toBeInTheDocument();
          expect(
            screen.getByText("42 problems found in 3 columns. Nothing was imported.")
          ).toBeInTheDocument();
          expect(screen.getByText("'Tenure' must be a number, found 'five'")).toBeInTheDocument();
        },
        { timeout: 3000 }
      );

      // Filter by column
      const filterSelect = screen.getByLabelText(/filter by column/i);
      fireEvent.change(filterSelect, { target: { value: "gender" } });

      await waitFor(() => {
        expect(screen.getByText("'Gender' value 'Unknown' is not recognized.")).toBeInTheDocument();
        expect(
          screen.queryByText("'Tenure' must be a number, found 'five'")
        ).not.toBeInTheDocument();
      });
    });
  });

  describe("Upload History States", () => {
    it("renders empty state when no uploads exist", async () => {
      (global.fetch as jest.Mock).mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({ items: [], total: 0 }),
      });

      renderUploadPage();

      await waitFor(() => {
        expect(screen.getByText(/no uploads yet/i)).toBeInTheDocument();
        expect(
          screen.getByText(/upload your first institutional dataset above/i)
        ).toBeInTheDocument();
      });
    });

    it("renders error state with retry button when history fetch fails", async () => {
      (global.fetch as jest.Mock).mockImplementation((url: string) => {
        if (url.includes("/api/datasets")) {
          return Promise.resolve({ ok: false, status: 500, json: async () => ({}) });
        }
        return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
      });

      renderUploadPage();

      await waitFor(() => {
        expect(screen.getByText(/history unavailable/i)).toBeInTheDocument();
        expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
      });
    });
  });

  describe("Role Security Guard", () => {
    it("blocks Viewer role from accessing /upload and displays 403 Forbidden card", async () => {
      renderUploadPage(mockViewerUser);

      await waitFor(() => {
        expect(screen.queryByText(/1\. Prepare Your Data/i)).not.toBeInTheDocument();
        expect(screen.getByText(/you don't have access to this page/i)).toBeInTheDocument();
        expect(screen.getByText(/restricted to/i)).toBeInTheDocument();
      });
    });
  });

  describe("Accessibility (jest-axe)", () => {
    it("passes accessibility compliance checks in Step 1", async () => {
      const { container } = renderUploadPage();
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });
  });
});
