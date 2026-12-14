import * as React from "react";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import BenchmarksPage from "@/app/benchmarks/page";
import { HorizontalRangeChart } from "@/components/benchmarks/horizontal-range-chart";
import { BenchmarkCard } from "@/components/benchmarks/benchmark-card";
import { useAuth } from "@/components/auth/auth-provider";
import { BenchmarkCompareResponse, BenchmarkPercentiles } from "@/types/benchmark";

expect.extend(toHaveNoViolations);

// Mock next/navigation
let mockSearchParams = new URLSearchParams();
const mockPush = jest.fn();

jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
    replace: jest.fn(),
  }),
  usePathname: () => "/benchmarks",
  useSearchParams: () => mockSearchParams,
}));

// Mock auth provider
jest.mock("@/components/auth/auth-provider", () => ({
  useAuth: jest.fn(),
}));

const SAMPLE_PERCENTILES: BenchmarkPercentiles = {
  p10: 1.5,
  p25: 6.2,
  p50: 12.8,
  p75: 20.4,
  p90: 29.5,
};

const SAMPLE_COMPARE: BenchmarkCompareResponse = {
  tenant_status: "available",
  tenant_pay_gap: 11.2,
  measure: "median",
  benchmark_status: "ok",
  benchmark_percentiles: SAMPLE_PERCENTILES,
  benchmark_n_employers: 450,
  percentile_band: "p25_to_p50",
  comparability: [
    "Units: UK statutory benchmark uses gross hourly pay rate; platform metric uses annual base salary.",
    "Population: UK benchmark reflects whole-employer UK payroll; platform reflects active sample.",
    "Definition: Positive value indicates men earn more than women; 0% indicates equal pay.",
    "Not like-for-like: Reference distribution provides context, not a legal compliance standard.",
  ],
  tenant_provenance: "tenant_internal",
  source: {
    name: "UK Government Gender Pay Gap Service",
    licence: "Open Government Licence v3.0 (OGL v3.0)",
    attribution: "Contains public sector information licensed under the Open Government Licence v3.0.",
    url: "https://gender-pay-gap.service.gov.uk",
  },
};

describe("UK Gender Pay Gap Reference Benchmarking", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockSearchParams = new URLSearchParams();
    (useAuth as jest.Mock).mockReturnValue({
      user: {
        id: "admin-1",
        email: "admin@demo.com",
        role: "admin",
        tenant_id: "t1",
        is_active: true,
      },
    });

    global.fetch = jest.fn((url: string) => {
      if (url.includes("/api/privacy/consent")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: async () => ({
            has_consent: true,
            requires_prompt: false,
          }),
        } as Response);
      }
      if (url.includes("/api/benchmarks/meta")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () =>
            Promise.resolve({
              years: [2024, 2023, 2022],
              default_year: 2024,
              sectors: ["Education", "Manufacturing", "Information and communication"],
              size_bands: ["250 to 499", "500 to 999", "1000 to 4999"],
              total_records: 94203,
              licence: "Open Government Licence v3.0 (OGL v3.0)",
              attribution: "Contains public sector information licensed under the Open Government Licence v3.0.",
            }),
        } as Response);
      }
      if (url.includes("/api/benchmarks/compare")) {
        return Promise.resolve({
          ok: true,
          status: 200,
          json: () => Promise.resolve(SAMPLE_COMPARE),
        } as Response);
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => ({}),
      } as Response);
    }) as any;
  });

  describe("HorizontalRangeChart Component", () => {
    it("renders distribution percentiles, median marker, and institution marker", () => {
      render(
        <HorizontalRangeChart
          percentiles={SAMPLE_PERCENTILES}
          tenantValue={11.2}
          tenantStatus="available"
          percentileBand="p25_to_p50"
          measureLabel="Median"
          sectorLabel="Education"
          year={2024}
          nEmployers={450}
        />
      );

      // Verify percentiles are in text
      expect(screen.getByText("1.5%")).toBeInTheDocument();
      expect(screen.getByText("6.2%")).toBeInTheDocument();
      expect(screen.getAllByText("12.8%").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText("20.4%")).toBeInTheDocument();
      expect(screen.getByText("29.5%")).toBeInTheDocument();

      // Verify institution marker
      expect(screen.getByText(/Your Org: 11.2%/)).toBeInTheDocument();
      expect(screen.getByText(/450 employers/)).toBeInTheDocument();
    });

    it("toggles between graphical range chart and accessible data table", () => {
      render(
        <HorizontalRangeChart
          percentiles={SAMPLE_PERCENTILES}
          tenantValue={11.2}
          tenantStatus="available"
          percentileBand="p25_to_p50"
          measureLabel="Median"
        />
      );

      const toggleBtn = screen.getByRole("button", { name: /view as table/i });
      expect(toggleBtn).toBeInTheDocument();

      // Click to toggle table view
      fireEvent.click(toggleBtn);

      expect(screen.getByText(/National Median \(p50\)/)).toBeInTheDocument();
      expect(screen.getByText(/Your Institution/)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /view chart/i })).toBeInTheDocument();
    });

    it("provides an aria-label on the chart element summarizing distribution for screen readers", () => {
      render(
        <HorizontalRangeChart
          percentiles={SAMPLE_PERCENTILES}
          tenantValue={11.2}
          tenantStatus="available"
          percentileBand="p25_to_p50"
          measureLabel="Median"
          year={2024}
        />
      );

      const chartImg = screen.getByRole("img");
      expect(chartImg).toHaveAttribute(
        "aria-label",
        expect.stringContaining("UK Gender Pay Gap Median Distribution (2024)")
      );
      expect(chartImg.getAttribute("aria-label")).toContain("median is 12.8%");
    });
  });

  describe("BenchmarkCard (Compact Widget)", () => {
    it("renders institution pay gap and link to full benchmarks page", () => {
      render(<BenchmarkCard comparison={SAMPLE_COMPARE} />);

      expect(screen.getByText("11.2%")).toBeInTheDocument();
      expect(screen.getByText(/25th – 50th Percentile/)).toBeInTheDocument();
      expect(screen.getByRole("link", { name: /explore full distribution/i })).toHaveAttribute(
        "href",
        "/benchmarks"
      );
    });

    it("handles privacy-suppressed state gracefully", () => {
      const suppressedCompare: BenchmarkCompareResponse = {
        ...SAMPLE_COMPARE,
        tenant_status: "suppressed",
        tenant_pay_gap: null,
        percentile_band: "suppressed",
      };
      render(<BenchmarkCard comparison={suppressedCompare} />);

      expect(screen.getByText(/Suppressed by privacy rules/i)).toBeInTheDocument();
      expect(screen.getByText("Privacy Suppressed")).toBeInTheDocument();
    });
  });

  describe("BenchmarksPage Full Flow & Accessibility", () => {
    it("renders page header, filters, distribution chart, and comparability notices", async () => {
      render(<BenchmarksPage />);

      await waitFor(() => {
        expect(screen.getByText("Public Benchmarking")).toBeInTheDocument();
      });

      // Wait for async data loading to complete
      await waitFor(() => {
        expect(screen.getByText(/How to Read This Distribution/i)).toBeInTheDocument();
      });

      // Verify controls
      expect(screen.getByLabelText(/reporting year/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/industrial sector/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/employer size band/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /median hourly gap/i })).toBeInTheDocument();

      // Verify comparability cards
      expect(screen.getByText(/How to Read This Distribution/i)).toBeInTheDocument();
      expect(screen.getByText(/Not Like-for-Like: Comparability Differences/i)).toBeInTheDocument();

      // Verify OGL attribution
      expect(screen.getAllByText(/Open Government Licence v3.0/i).length).toBeGreaterThanOrEqual(1);
    });

    it("passes accessibility standards (axe) in light and dark modes", async () => {
      const { container } = render(<BenchmarksPage />);

      await waitFor(() => {
        expect(screen.getByText("Public Benchmarking")).toBeInTheDocument();
      });

      await waitFor(() => {
        expect(screen.getByText(/How to Read This Distribution/i)).toBeInTheDocument();
      });

      // 1. Test Light Theme
      const lightResults = await axe(container);
      expect(lightResults).toHaveNoViolations();

      // 2. Test Dark Theme
      container.classList.add("dark");
      const darkResults = await axe(container);
      expect(darkResults).toHaveNoViolations();
    });
  });
});
