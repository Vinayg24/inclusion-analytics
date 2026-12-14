import * as React from "react";
import { render, screen, waitFor, fireEvent, act } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import { AssistantPanel } from "@/components/assistant/assistant-panel";
import AssistantPage from "@/app/assistant/page";
import { FIXTURE_ASSISTANT_ASK, FIXTURE_ASSISTANT_SUGGESTIONS } from "@/mocks/fixtures";

expect.extend(toHaveNoViolations);

if (typeof window !== "undefined") {
  window.HTMLElement.prototype.scrollIntoView = jest.fn();
}

// Mock next/navigation
const mockPush = jest.fn();
jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: jest.fn(),
  }),
  usePathname: () => "/assistant",
  useSearchParams: () => new URLSearchParams(),
}));

// Mock auth provider
jest.mock("@/components/auth/auth-provider", () => ({
  useAuth: () => ({
    user: { id: "user-1", email: "admin@test.edu", role: "admin", can_view_pay_gap: true },
    tenant: { id: "tenant-1", name: "Test University", settings: { assistant_enabled: true } },
    token: "fake-token",
    isLoading: false,
  }),
}));

describe("AssistantPanel", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    global.fetch = jest.fn();
  });

  it("renders header, disclaimer notice, and suggestion chips", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => FIXTURE_ASSISTANT_SUGGESTIONS,
    });

    let container: HTMLElement;
    await act(async () => {
      const rendered = render(<AssistantPanel />);
      container = rendered.container;
    });

    expect(screen.getByText("Evidence-Constrained")).toBeInTheDocument();
    expect(screen.getByText(/AI-generated • Verify against dashboard/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Ask a question about platform metrics/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Suggested Questions")).toBeInTheDocument();
    });

    const results = await axe(container!);
    expect(results).toHaveNoViolations();
  });

  it("submitting a question renders user query, assistant answer, and citation chips", async () => {
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => FIXTURE_ASSISTANT_SUGGESTIONS,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => FIXTURE_ASSISTANT_ASK,
      });

    await act(async () => {
      render(<AssistantPanel />);
    });

    const textarea = screen.getByPlaceholderText(/Ask a question about platform metrics/i);
    fireEvent.change(textarea, { target: { value: "What is our overall active headcount?" } });

    const submitBtn = screen.getByRole("button", { name: /Send message/i });
    await act(async () => {
      fireEvent.click(submitBtn);
    });

    // Verify user message appears
    expect(screen.getByText("What is our overall active headcount?")).toBeInTheDocument();

    // Verify assistant answer appears
    await waitFor(() => {
      expect(screen.getByText(/median unadjusted gender pay gap is 11.7%/i)).toBeInTheDocument();
    });

    // Verify citation chips are rendered
    expect(screen.getByText("Pay Gap Drilldown")).toBeInTheDocument();
  });

  it("clicking a suggestion chip triggers question submission", async () => {
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => FIXTURE_ASSISTANT_SUGGESTIONS,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => FIXTURE_ASSISTANT_ASK,
      });

    await act(async () => {
      render(<AssistantPanel />);
    });

    await waitFor(() => {
      expect(screen.getByText(FIXTURE_ASSISTANT_SUGGESTIONS.suggestions[0])).toBeInTheDocument();
    });

    const chip = screen.getByText(FIXTURE_ASSISTANT_SUGGESTIONS.suggestions[0]);
    await act(async () => {
      fireEvent.click(chip);
    });

    await waitFor(() => {
      expect(screen.getByText(FIXTURE_ASSISTANT_SUGGESTIONS.suggestions[0])).toBeInTheDocument();
      expect(screen.getByText(/median unadjusted gender pay gap is 11.7%/i)).toBeInTheDocument();
    });
  });

  it("displays calm graceful message on provider network failure", async () => {
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => FIXTURE_ASSISTANT_SUGGESTIONS,
      })
      .mockRejectedValueOnce(new Error("Network timeout"));

    await act(async () => {
      render(<AssistantPanel />);
    });

    const textarea = screen.getByPlaceholderText(/Ask a question about platform metrics/i);
    fireEvent.change(textarea, { target: { value: "What is the pay gap?" } });

    const submitBtn = screen.getByRole("button", { name: /Send message/i });
    await act(async () => {
      fireEvent.click(submitBtn);
    });

    await waitFor(() => {
      expect(screen.getByText(/temporarily unavailable/i)).toBeInTheDocument();
      expect(screen.getByText(/rest of your platform analytics and dashboards remain fully operational/i)).toBeInTheDocument();
    });
  });

  it("displays disabled message when 403 Forbidden is returned", async () => {
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => FIXTURE_ASSISTANT_SUGGESTIONS,
      })
      .mockResolvedValueOnce({
        ok: false,
        status: 403,
      });

    await act(async () => {
      render(<AssistantPanel />);
    });

    const textarea = screen.getByPlaceholderText(/Ask a question about platform metrics/i);
    fireEvent.change(textarea, { target: { value: "What is the pay gap?" } });

    const submitBtn = screen.getByRole("button", { name: /Send message/i });
    await act(async () => {
      fireEvent.click(submitBtn);
    });

    await waitFor(() => {
      expect(screen.getByText(/disabled for this tenant by default/i)).toBeInTheDocument();
    });
  });

  it("renders the full /assistant page without accessibility violations", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => FIXTURE_ASSISTANT_SUGGESTIONS,
    });

    let container: HTMLElement;
    await act(async () => {
      const rendered = render(<AssistantPage />);
      container = rendered.container;
    });

    expect(screen.getByRole("heading", { name: "Metrics Assistant" })).toBeInTheDocument();
    expect(screen.getByText("Evidence-Constrained")).toBeInTheDocument();

    const results = await axe(container!);
    expect(results).toHaveNoViolations();
  });
});
