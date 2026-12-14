import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import LoginPage from "@/app/login/page";
import RegisterPage from "@/app/register/page";
import { AuthContext, AuthContextType } from "@/components/auth/auth-provider";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { getNavItemsForRole } from "@/lib/navigation";
import { User } from "@/types/models";

// Mock next/navigation
const mockPush = jest.fn();
const mockReplace = jest.fn();
let mockSearchParams = new URLSearchParams();

jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: mockReplace,
  }),
  useSearchParams: () => mockSearchParams,
  usePathname: () => "/dashboard",
}));

describe("Authentication & Role-Based Access Control", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockSearchParams = new URLSearchParams();
  });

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

  const renderWithAuth = (ui: React.ReactNode, authOverrides: Partial<AuthContextType> = {}) => {
    const defaultAuth: AuthContextType = {
      user: null,
      isLoading: false,
      login: jest.fn().mockResolvedValue(mockAdminUser),
      logout: jest.fn().mockResolvedValue(undefined),
      refreshUser: jest.fn().mockResolvedValue(null),
      ...authOverrides,
    };

    return {
      ...render(<AuthContext.Provider value={defaultAuth}>{ui}</AuthContext.Provider>),
      authContext: defaultAuth,
    };
  };

  describe("1. Login Flow", () => {
    it("submits valid credentials and triggers successful login redirect", async () => {
      const mockLogin = jest.fn().mockResolvedValue(mockAdminUser);
      renderWithAuth(<LoginPage />, { login: mockLogin });

      const emailInput = screen.getByLabelText(/institutional email/i);
      const passwordInput = screen.getByLabelText(/^Password\s*\*?$/i);
      const submitBtn = screen.getByRole("button", { name: /sign in/i });

      await userEvent.clear(emailInput);
      await userEvent.type(emailInput, "admin@demo.com");
      await userEvent.clear(passwordInput);
      await userEvent.type(passwordInput, "DemoAdmin123!");

      fireEvent.click(submitBtn);

      await waitFor(() => {
        expect(mockLogin).toHaveBeenCalledWith("admin@demo.com", "DemoAdmin123!");
        expect(mockPush).toHaveBeenCalledWith("/dashboard");
      });
    });

    it("displays generic error on invalid credentials without leaking email existence", async () => {
      const mockLogin = jest.fn().mockRejectedValue(new Error("Email or password is incorrect"));
      renderWithAuth(<LoginPage />, { login: mockLogin });

      const emailInput = screen.getByLabelText(/institutional email/i);
      const passwordInput = screen.getByLabelText(/^Password\s*\*?$/i);
      const submitBtn = screen.getByRole("button", { name: /sign in/i });

      await userEvent.clear(emailInput);
      await userEvent.type(emailInput, "nonexistent@demo.com");
      await userEvent.clear(passwordInput);
      await userEvent.type(passwordInput, "WrongPassword123!");

      fireEvent.click(submitBtn);

      await waitFor(() => {
        expect(screen.getByText(/email or password is incorrect/i)).toBeInTheDocument();
      });
    });

    it("focuses first invalid field when submitting empty form", async () => {
      renderWithAuth(<LoginPage />);

      const emailInput = screen.getByLabelText(/institutional email/i);
      const passwordInput = screen.getByLabelText(/^Password\s*\*?$/i);
      const submitBtn = screen.getByRole("button", { name: /sign in/i });

      await userEvent.clear(emailInput);
      await userEvent.clear(passwordInput);

      fireEvent.click(submitBtn);

      await waitFor(() => {
        expect(screen.getByText(/email address is required/i)).toBeInTheDocument();
        expect(document.activeElement).toBe(emailInput);
      });
    });

    it("passes accessibility check with jest-axe", async () => {
      const { container } = renderWithAuth(<LoginPage />);
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });
  });

  describe("2. Registration Stepper & State Preservation", () => {
    it("preserves Step 1 values when navigating back from Step 2", async () => {
      renderWithAuth(<RegisterPage />);

      // Step 1: Fill Institution Details
      const instNameInput = screen.getByLabelText(/institution name/i);
      const domainInput = screen.getByLabelText(/domain/i);

      await userEvent.clear(instNameInput);
      await userEvent.type(instNameInput, "Apex Institute of Tech");
      await userEvent.clear(domainInput);
      await userEvent.type(domainInput, "apex.edu");

      const continueBtn = screen.getByRole("button", { name: /continue to admin account/i });
      fireEvent.click(continueBtn);

      // Verify Step 2 is active
      await waitFor(() => {
        expect(screen.getByLabelText(/full name/i)).toBeInTheDocument();
      });

      // Navigate back
      const backBtn = screen.getByRole("button", { name: /back/i });
      fireEvent.click(backBtn);

      // Verify Step 1 fields are preserved
      await waitFor(() => {
        expect(screen.getByLabelText(/institution name/i)).toHaveValue("Apex Institute of Tech");
        expect(screen.getByLabelText(/domain/i)).toHaveValue("apex.edu");
      });
    });

    it("displays live password strength checklist in Step 2", async () => {
      renderWithAuth(<RegisterPage />);

      fireEvent.change(screen.getByLabelText(/institution name/i), {
        target: { value: "Apex Institute of Tech" },
      });
      fireEvent.change(screen.getByLabelText(/domain/i), {
        target: { value: "apex.edu" },
      });

      // Navigate to Step 2
      const continueBtn = screen.getByRole("button", { name: /continue to admin account/i });
      fireEvent.click(continueBtn);

      const passwordInput = await screen.findByPlaceholderText("Create secure password");
      await userEvent.type(passwordInput, "Abc1!");

      // Verify checklist items update
      expect(screen.getByText(/at least 8 characters/i)).toBeInTheDocument();
      expect(screen.getByText(/special character/i)).toBeInTheDocument();
    });
  });

  describe("3. Route Protection & Role Isolation", () => {
    it("redirects unauthenticated users to /login?next=...", () => {
      renderWithAuth(
        <ProtectedRoute>
          <div>Protected Content</div>
        </ProtectedRoute>,
        { user: null, isLoading: false }
      );

      expect(screen.queryByText("Protected Content")).not.toBeInTheDocument();
      expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("/login?next="));
    });

    it("renders friendly 403 Forbidden page for mismatched roles", () => {
      renderWithAuth(
        <ProtectedRoute requiredRole="admin">
          <div>Admin Only Content</div>
        </ProtectedRoute>,
        { user: mockViewerUser, isLoading: false }
      );

      expect(screen.queryByText("Admin Only Content")).not.toBeInTheDocument();
      expect(screen.getByText(/you don't have access to this page/i)).toBeInTheDocument();
      expect(screen.getByText(/restricted to/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /back to dashboard/i })).toBeInTheDocument();
    });

    it("allows admin users to view admin routes", () => {
      renderWithAuth(
        <ProtectedRoute requiredRole="admin">
          <div>Admin Only Content</div>
        </ProtectedRoute>,
        { user: mockAdminUser, isLoading: false }
      );

      expect(screen.getByText("Admin Only Content")).toBeInTheDocument();
    });

    it("filters navigation items strictly by role", () => {
      const adminItems = getNavItemsForRole("admin");
      const viewerItems = getNavItemsForRole("viewer");

      const adminLabels = adminItems.map((i) => i.label);
      const viewerLabels = viewerItems.map((i) => i.label);

      expect(adminLabels).toContain("Upload Data");
      expect(adminLabels).toContain("Audit Log");
      expect(adminLabels).toContain("Dashboard");

      expect(viewerLabels).not.toContain("Upload Data");
      expect(viewerLabels).not.toContain("Audit Log");
      expect(viewerLabels).toContain("Dashboard");
      expect(viewerLabels).toContain("Alerts");
    });
  });
});
