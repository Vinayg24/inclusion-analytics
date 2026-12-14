import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import TenantSettingsPage from "@/app/settings/tenant/page";
import { AuthContext, AuthContextType } from "@/components/auth/auth-provider";
import { User } from "@/types/models";

const mockPush = jest.fn();
jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush, replace: jest.fn() }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/settings/tenant",
}));

describe("Tenant Settings (/settings/tenant)", () => {
  const mockAdmin: User = {
    id: "admin-1",
    email: "admin@demo.com",
    role: "admin",
    tenant_id: "tenant-1",
    is_active: true,
    created_at: new Date().toISOString(),
  };

  const mockViewer: User = {
    id: "viewer-1",
    email: "viewer@demo.com",
    role: "viewer",
    tenant_id: "tenant-1",
    is_active: true,
    created_at: new Date().toISOString(),
  };

  const renderSettings = (user: User = mockAdmin) => {
    const authVal: AuthContextType = {
      user,
      isLoading: false,
      login: jest.fn(),
      logout: jest.fn(),
      refreshUser: jest.fn().mockResolvedValue(user),
    };

    return render(
      <AuthContext.Provider value={authVal}>
        <TenantSettingsPage />
      </AuthContext.Provider>
    );
  };

  beforeEach(() => {
    jest.clearAllMocks();
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes("/api/tenants/me")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            id: "tenant-1",
            name: "Demo University",
            domain: "demo.com",
          }),
        });
      }
      return Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    });
  });

  it("fetches and displays current tenant configuration", async () => {
    renderSettings();

    const nameInput = await screen.findByLabelText(/institution name \*/i);
    expect(nameInput).toHaveValue("Demo University");
    expect(screen.getByLabelText(/primary domain \*/i)).toHaveValue("demo.com");
  });

  it("performs inline validation when clearing required fields", async () => {
    renderSettings();

    const nameInput = await screen.findByLabelText(/institution name \*/i);
    await userEvent.clear(nameInput);

    const saveBtn = screen.getByRole("button", { name: /save changes/i });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(screen.getByText("Institution name is required.")).toBeInTheDocument();
    });
  });

  it("displays unsaved-changes warning banner when modifying values", async () => {
    renderSettings();

    const nameInput = await screen.findByLabelText(/institution name \*/i);
    await userEvent.type(nameInput, " Extension");

    await waitFor(() => {
      expect(screen.getByText(/you have unsaved changes/i)).toBeInTheDocument();
    });
  });

  it("submits PUT /api/tenants/me on valid save", async () => {
    renderSettings();

    const nameInput = await screen.findByLabelText(/institution name \*/i);
    await userEvent.clear(nameInput);
    await userEvent.type(nameInput, "Metropolitan University");

    const saveBtn = screen.getByRole("button", { name: /save changes/i });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        "/api/tenants/me",
        expect.objectContaining({
          method: "PUT",
        })
      );
    });
  });

  it("blocks Viewer user and displays 403 Forbidden card", async () => {
    renderSettings(mockViewer);

    await waitFor(() => {
      expect(screen.queryByLabelText(/institution name \*/i)).not.toBeInTheDocument();
      expect(screen.getByText(/you don't have access to this page/i)).toBeInTheDocument();
    });
  });

  it("passes accessibility checks with jest-axe", async () => {
    const { container } = renderSettings();
    await screen.findByLabelText(/institution name \*/i);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
