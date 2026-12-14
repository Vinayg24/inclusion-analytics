import * as React from "react";
import { render, screen, fireEvent, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe, toHaveNoViolations } from "jest-axe";
import { CrossHighlightProvider } from "@/components/dashboard/cross-highlight-context";
import { DashboardHero } from "@/components/dashboard/dashboard-hero";
import { DashboardKpiRow } from "@/components/dashboard/dashboard-kpi-row";
import { DashboardFilterBar } from "@/components/dashboard/dashboard-filter-bar";
import { TrendChart } from "@/components/dashboard/trend-chart";
import { GapsInsightList } from "@/components/dashboard/gaps-insight-list";
import { DivergingBarChart } from "@/components/dashboard/diverging-bar-chart";
import { DepartmentHeatmap } from "@/components/dashboard/department-heatmap";
import { WorkforceCompositionChart } from "@/components/dashboard/workforce-composition-chart";
import { DepartmentTable } from "@/components/dashboard/department-table";
import { OnboardingBanner } from "@/components/dashboard/onboarding-banner";
import { DataProtectionStrip } from "@/components/dashboard/data-protection-strip";
import {
  FIXTURE_DEPARTMENTS_TABLE,
  FIXTURE_METRICS_COMPOSITION,
  FIXTURE_METRICS_HEATMAP,
  FIXTURE_METRICS_INSIGHTS,
  FIXTURE_METRICS_SUMMARY,
  FIXTURE_METRICS_TRENDS,
} from "@/mocks/fixtures";

expect.extend(toHaveNoViolations);

// Mock next/navigation
jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
  }),
  usePathname: () => "/dashboard",
  useSearchParams: () => new URLSearchParams(),
}));

describe("Modern Dashboard Analytics Components", () => {
  describe("DashboardHero", () => {
    it("renders data-driven headline and supporting text", () => {
      render(<DashboardHero summary={FIXTURE_METRICS_SUMMARY} isAdmin={true} />);

      expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
        "3 GAPS NEED YOUR ATTENTION."
      );
      expect(screen.getByText(/Demo University/i)).toBeInTheDocument();
      expect(screen.getByText(/Review gaps/i)).toBeInTheDocument();
      expect(screen.getByText(/Upload new data/i)).toBeInTheDocument();
    });

    it("hides upload action for non-admin viewers", () => {
      render(<DashboardHero summary={FIXTURE_METRICS_SUMMARY} isAdmin={false} />);

      expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
        "3 GAPS NEED YOUR ATTENTION."
      );
      expect(screen.queryByText(/Upload new data/i)).not.toBeInTheDocument();
    });

    it("passes accessibility scan with zero violations", async () => {
      const { container } = render(
        <DashboardHero summary={FIXTURE_METRICS_SUMMARY} isAdmin={true} />
      );
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });
  });

  describe("DashboardKpiRow", () => {
    it("renders all 4 core metrics with sparklines and tabular numerals", () => {
      render(
        <CrossHighlightProvider>
          <DashboardKpiRow summary={FIXTURE_METRICS_SUMMARY} isLoading={false} />
        </CrossHighlightProvider>
      );

      expect(screen.getByText("Under-represented share")).toBeInTheDocument();
      expect(screen.getByText("0.91")).toBeInTheDocument();
      expect(screen.getByText("Promotion gap")).toBeInTheDocument();
      expect(screen.getByText("-6.4")).toBeInTheDocument();
      expect(screen.getByText("Pay disparity")).toBeInTheDocument();
      expect(screen.getByText("7.8%")).toBeInTheDocument();
      expect(screen.getByText("Turnover velocity")).toBeInTheDocument();
      expect(screen.getByText("4.2%")).toBeInTheDocument();
    });

    it("renders skeletons when isLoading is true", () => {
      const { container } = render(
        <CrossHighlightProvider>
          <DashboardKpiRow isLoading={true} />
        </CrossHighlightProvider>
      );

      expect(container.querySelectorAll(".animate-pulse").length).toBeGreaterThan(0);
    });
  });

  describe("DepartmentTable & Privacy Suppression", () => {
    it("strictly masks groups smaller than 5 individuals", () => {
      render(
        <CrossHighlightProvider>
          <DepartmentTable departments={FIXTURE_DEPARTMENTS_TABLE} />
        </CrossHighlightProvider>
      );

      // Engineering (420 headcount) has values
      expect(screen.getByText("Engineering")).toBeInTheDocument();
      expect(screen.getByText("28.4%")).toBeInTheDocument();
      expect(screen.getByText("0.88")).toBeInTheDocument();

      // Executive Leadership (4 headcount < 5) MUST NOT show numbers
      expect(screen.getByText("Executive Leadership")).toBeInTheDocument();
      const hiddenLabels = screen.getAllByText(/Hidden \(< 5\)/i);
      expect(hiddenLabels.length).toBeGreaterThanOrEqual(1);

      // Verify no percentage or ratio is rendered for executive cohort
      expect(screen.queryByText("4.0%")).not.toBeInTheDocument();
      expect(screen.queryByText("0.40")).not.toBeInTheDocument();
    });

    it("highlights row on mouse enter", () => {
      render(
        <CrossHighlightProvider>
          <DepartmentTable departments={FIXTURE_DEPARTMENTS_TABLE} />
        </CrossHighlightProvider>
      );

      const engRow = screen.getByText("Engineering").closest("tr");
      expect(engRow).toBeInTheDocument();

      fireEvent.mouseEnter(engRow!);
      expect(engRow).toHaveClass("bg-primary-soft/60");

      fireEvent.mouseLeave(engRow!);
      expect(engRow).not.toHaveClass("bg-primary-soft/60");
    });
  });

  describe("DepartmentHeatmap Keyboard Navigation & Suppression", () => {
    it("renders heatmap cells and supports arrow-key navigation", async () => {
      render(
        <CrossHighlightProvider>
          <DepartmentHeatmap heatmapData={FIXTURE_METRICS_HEATMAP} />
        </CrossHighlightProvider>
      );

      expect(screen.getByText("Department × Group Disparity Heatmap")).toBeInTheDocument();
      const gridcells = screen.getAllByRole("gridcell");
      expect(gridcells.length).toBeGreaterThan(0);

      // Focus first cell
      gridcells[0].focus();
      expect(gridcells[0]).toHaveFocus();

      // Arrow right moves focus to next cell
      fireEvent.keyDown(gridcells[0], { key: "ArrowRight" });
      expect(gridcells[1]).toHaveFocus();

      // Arrow down moves focus to cell below
      fireEvent.keyDown(gridcells[1], { key: "ArrowDown" });
      expect(gridcells[1 + FIXTURE_METRICS_HEATMAP.groups.length]).toHaveFocus();
    });

    it("strictly suppresses cells with headcount < 5", () => {
      render(
        <CrossHighlightProvider>
          <DepartmentHeatmap heatmapData={FIXTURE_METRICS_HEATMAP} />
        </CrossHighlightProvider>
      );

      // Executive cells are suppressed
      const execCell = screen.getAllByLabelText(/Executive Leadership.*Hidden for privacy/i);
      expect(execCell.length).toBeGreaterThan(0);
    });
  });

  describe("WorkforceCompositionChart & DivergingBarChart", () => {
    it("renders donut chart with total headcount in centre", () => {
      render(
        <CrossHighlightProvider>
          <WorkforceCompositionChart compositionData={FIXTURE_METRICS_COMPOSITION} />
        </CrossHighlightProvider>
      );

      expect(screen.getByText("1,500")).toBeInTheDocument();
      expect(screen.getByText("Total Headcount")).toBeInTheDocument();
      expect(screen.getByText("Men")).toBeInTheDocument();
      expect(screen.getByText("51.3%")).toBeInTheDocument();
    });

    it("renders diverging horizontal bars with positive and negative indicators", () => {
      render(
        <CrossHighlightProvider>
          <DivergingBarChart />
        </CrossHighlightProvider>
      );

      expect(screen.getByText("Where Gaps Are Widest")).toBeInTheDocument();
      expect(screen.getByText("0 Parity")).toBeInTheDocument();
      expect(screen.getByText("-12.0 %")).toBeInTheDocument();
    });
  });

  describe("OnboardingBanner & DataProtectionStrip", () => {
    it("allows dismissing the onboarding checklist", () => {
      render(<OnboardingBanner isAdmin={true} hasUploadedData={true} />);

      expect(screen.getByText(/Setup Checklist/i)).toBeInTheDocument();
      const dismissBtn = screen.getByLabelText(/Dismiss setup checklist/i);
      fireEvent.click(dismissBtn);

      expect(screen.queryByText(/Setup Checklist/i)).not.toBeInTheDocument();
    });

    it("renders privacy protection strip and opens how-it-works modal", () => {
      render(<DataProtectionStrip suppressedCount={2} />);

      expect(screen.getByText(/2 small groups/i)).toBeInTheDocument();
      const howBtn = screen.getByText(/How this works/i);
      fireEvent.click(howBtn);

      expect(screen.getByText("The k ≥ 5 Privacy Rule")).toBeInTheDocument();
      expect(screen.getByText(/Secondary Cell Masking/i)).toBeInTheDocument();
    });
  });
});
