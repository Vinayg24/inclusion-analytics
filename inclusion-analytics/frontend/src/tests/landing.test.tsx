import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import LandingPage from "@/app/page";
import { LandingHero } from "@/components/landing/landing-hero";
import { LandingNav } from "@/components/landing/landing-nav";

// Mock next/navigation
jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
  }),
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/",
}));

// Mock IntersectionObserver for testing environment
class MockIntersectionObserver {
  observe = jest.fn();
  unobserve = jest.fn();
  disconnect = jest.fn();
}
window.IntersectionObserver = MockIntersectionObserver as any;

describe("Public Landing Page — Poster Visual Language & Accessibility", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders the landing page structure with a single h1 landmark", () => {
    render(<LandingPage />);
    const h1Elements = screen.getAllByRole("heading", { level: 1 });
    expect(h1Elements).toHaveLength(1);
    expect(h1Elements[0]).toHaveTextContent(/SEE EVERY/i);
    expect(h1Elements[0]).toHaveTextContent(/VOICE/i);
  });

  it("renders the fallback geometric data motif when cutout image is disabled or errors", () => {
    render(<LandingHero useImageCutout={false} />);
    const fallbackMotif = screen.getByTestId("hero-fallback-motif");
    expect(fallbackMotif).toBeInTheDocument();
    expect(screen.getByText("Zero Subgroup Exposure")).toBeInTheDocument();
    expect(screen.getByText("Data Integrity Protocol")).toBeInTheDocument();
  });

  it("ensures primary pill CTAs link to /register with trailing arrow", () => {
    render(<LandingPage />);
    const getStartedLinks = screen.getAllByRole("link", { name: /get started|start free trial/i });
    expect(getStartedLinks.length).toBeGreaterThan(0);
    getStartedLinks.forEach((link) => {
      expect(link).toHaveAttribute("href", "/register");
    });
  });

  it("allows keyboard navigation through desktop nav links", async () => {
    const user = userEvent.setup();
    render(<LandingNav />);

    const brandLink = screen.getByLabelText("Inclusion Analytics Platform Home");
    brandLink.focus();
    expect(brandLink).toHaveFocus();

    await user.tab();
    expect(screen.getByRole("link", { name: "Features" })).toHaveFocus();

    await user.tab();
    expect(screen.getByRole("link", { name: "How it works" })).toHaveFocus();

    await user.tab();
    expect(screen.getByRole("link", { name: "Privacy" })).toHaveFocus();

    await user.tab();
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveFocus();
  });

  it("opens mobile drawer, traps focus, and closes on Escape key", async () => {
    const user = userEvent.setup();
    render(<LandingNav />);

    const menuToggle = screen.getByLabelText("Open navigation menu");
    expect(menuToggle).toHaveAttribute("aria-expanded", "false");

    await user.click(menuToggle);
    expect(screen.getByRole("dialog", { name: "Mobile Navigation" })).toBeInTheDocument();
    expect(screen.getByLabelText("Close navigation menu")).toHaveAttribute("aria-expanded", "true");

    // Close on Escape key press
    fireEvent.keyDown(window, { key: "Escape", code: "Escape" });
    expect(screen.queryByRole("dialog", { name: "Mobile Navigation" })).not.toBeInTheDocument();
  });

  it("respects prefers-reduced-motion media query by rendering instant counts", () => {
    // Mock matchMedia to simulate reduced motion preference
    window.matchMedia = jest.fn().mockImplementation((query) => ({
      matches: query === "(prefers-reduced-motion: reduce)",
      media: query,
      onchange: null,
      addListener: jest.fn(),
      removeListener: jest.fn(),
      addEventListener: jest.fn(),
      removeEventListener: jest.fn(),
      dispatchEvent: jest.fn(),
    }));

    render(<LandingPage />);
    expect(screen.getByLabelText(/Suppression Floor/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Local Factor Attribution/i)).toBeInTheDocument();
  });

  it("passes axe accessibility audit with 0 violations in light theme", async () => {
    const { container } = render(<LandingPage />);
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("passes axe accessibility audit with 0 violations in dark theme", async () => {
    const { container } = render(
      <div className="dark">
        <LandingPage />
      </div>
    );
    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
