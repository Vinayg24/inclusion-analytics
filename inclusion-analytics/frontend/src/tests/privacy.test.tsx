import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ConsentModal } from "@/components/upload/consent-modal";
import PrivacyPolicyPage from "@/app/privacy/page";
import TermsOfServicePage from "@/app/terms/page";
import PrivacySettingsPage from "@/app/settings/privacy/page";
import { AuthContext, AuthContextType } from "@/components/auth/auth-provider";
import { User } from "@/types/models";
import { PRIVACY_PLACEHOLDERS } from "@/lib/privacy-constants";

// Mock next/navigation
jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: jest.fn(), replace: jest.fn() }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/settings/privacy",
}));

// Mock URL blob methods
global.URL.createObjectURL = jest.fn(() => "blob:mock-url");
global.URL.revokeObjectURL = jest.fn();

describe("Privacy & Data Controls Frontend Suite", () => {
  const mockAdminUser: User = {
    id: "admin-1",
    email: "admin@institution.edu",
    role: "admin",
    tenant_id: "tenant-1",
    is_active: true,
    created_at: new Date().toISOString(),
  };

  const mockViewerUser: User = {
    id: "viewer-1",
    email: "viewer@institution.edu",
    role: "viewer",
    tenant_id: "tenant-1",
    is_active: true,
    created_at: new Date().toISOString(),
  };

  beforeEach(() => {
    jest.clearAllMocks();
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes("/api/privacy/settings")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            suppression_threshold: 5,
            explainability_disabled: false,
            retention_months: 12,
            keep_aggregates_after_purge: false,
            is_demo_data: true,
            deletion_pending: false,
            cooling_off_until: null,
          }),
        });
      }
      if (url.includes("/api/privacy/consents/history")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            items: [
              {
                id: "c-1",
                user_email: "admin@institution.edu",
                version: "1.0",
                text_hash: "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                accepted_at: new Date().toISOString(),
                ip_address: "127.0.0.1",
              },
            ],
          }),
        });
      }
      if (url.includes("/api/tenants/me")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            id: "tenant-1",
            name: "Demo University",
            domain: "demo.edu",
          }),
        });
      }
      if (url.includes("/api/privacy/consent")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            status: "recorded",
            version: "1.0",
            accepted_at: new Date().toISOString(),
          }),
        });
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => ({}),
      });
    });
  });

  describe("1. Pre-Upload Consent Modal", () => {
    it("renders both required checkboxes and keeps submit button disabled until both are checked", async () => {
      const handleGranted = jest.fn();
      const handleClose = jest.fn();

      render(
        <ConsentModal
          isOpen={true}
          onClose={handleClose}
          onConsentGranted={handleGranted}
        />
      );

      expect(screen.getByText(/Institutional Data Authority & Notice/i)).toBeInTheDocument();
      expect(screen.getByText(/Authority & Lawful Purpose/i)).toBeInTheDocument();
      expect(screen.getByText(/Pseudonymisation & De-identification/i)).toBeInTheDocument();

      const submitButton = screen.getByRole("button", { name: /Confirm & Proceed to Upload/i });
      expect(submitButton).toBeDisabled();

      // Check only authority checkbox
      const checkboxes = screen.getAllByRole("checkbox");
      expect(checkboxes).toHaveLength(2);

      fireEvent.click(checkboxes[0]);
      expect(submitButton).toBeDisabled();

      // Check second checkbox
      fireEvent.click(checkboxes[1]);
      expect(submitButton).toBeEnabled();

      // Submit
      fireEvent.click(submitButton);

      await waitFor(() => {
        expect(global.fetch).toHaveBeenCalledWith(
          "/api/privacy/consent",
          expect.objectContaining({
            method: "POST",
            body: expect.stringContaining('"version":"1.0"'),
          })
        );
        expect(handleGranted).toHaveBeenCalled();
      });
    });
  });

  describe("2. Public Privacy Policy (/privacy)", () => {
    it("renders real platform behavior, suppression floor k < 5, and visible placeholders", () => {
      render(<PrivacyPolicyPage />);

      expect(screen.getByRole("heading", { level: 1, name: /Privacy Policy/i })).toBeInTheDocument();
      expect(screen.getAllByText(PRIVACY_PLACEHOLDERS.INSTITUTION_NAME).length).toBeGreaterThan(0);
      expect(screen.getByText(PRIVACY_PLACEHOLDERS.LAST_UPDATED_DATE)).toBeInTheDocument();

      // Real behavior verification
      expect(screen.getByText(/Small Group Privacy Floor \(k < 5 Suppression\)/i)).toBeInTheDocument();
      expect(screen.getByText(/Administrator Role/i)).toBeInTheDocument();
      expect(screen.getByText(/Viewer Role/i)).toBeInTheDocument();
      expect(screen.getByText(/Institution Deletion \(7-Day Cooling Off\)/i)).toBeInTheDocument();
    });
  });

  describe("3. Public Terms of Service (/terms)", () => {
    it("renders decision support disclaimer and anti-reidentification obligations", () => {
      render(<TermsOfServicePage />);

      expect(screen.getByRole("heading", { level: 1, name: /Terms of Service/i })).toBeInTheDocument();
      expect(screen.getAllByText(/Decision Support Disclaimer/i).length).toBeGreaterThan(0);
      expect(screen.getByText(/Advisory Nature of Analytical & Machine Learning Models/i)).toBeInTheDocument();
      expect(screen.getAllByText(/Suppression & Anti-Reidentification/i).length).toBeGreaterThan(0);
      expect(screen.getByText(/7-Day Cooling-Off Period/i)).toBeInTheDocument();
    });
  });

  describe("4. Privacy Settings Page (/settings/privacy)", () => {
    const renderSettings = (user: User = mockAdminUser) => {
      const authContextValue: AuthContextType = {
        user,
        isLoading: false,
        login: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn().mockResolvedValue(user),
      };

      return render(
        <AuthContext.Provider value={authContextValue}>
          <PrivacySettingsPage />
        </AuthContext.Provider>
      );
    };

    it("displays immutable suppression threshold, retention window, and data provenance badge for Admin", async () => {
      renderSettings(mockAdminUser);

      await waitFor(() => {
        expect(screen.getByText(/Privacy & Data Controls/i)).toBeInTheDocument();
      });

      await waitFor(() => {
        expect(screen.getByText(/Data Provenance: Demo Data/i)).toBeInTheDocument();
        expect(screen.getByText(/k = 5 \(Immutable\)/i)).toBeInTheDocument();
      });

      expect(screen.getByText(/Disable Individual Machine Learning Explanations/i)).toBeInTheDocument();
      expect(screen.getByText(/Retention Window/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Export Bundle/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Erase Record/i })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Delete Institution/i })).toBeInTheDocument();
    });

    it("blocks Viewer from accessing privacy settings (renders 403 Access Denied)", async () => {
      renderSettings(mockViewerUser);

      await waitFor(() => {
        expect(screen.getByText(/You don't have access to this page/i)).toBeInTheDocument();
      });
      expect(screen.queryByText(/Privacy & Data Controls/i)).not.toBeInTheDocument();
      expect(screen.queryByText(/k = 5 \(Immutable\)/i)).not.toBeInTheDocument();
    });
  });
});
