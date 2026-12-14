import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { axe } from "jest-axe";
import { StatTile } from "@/components/ui/stat-tile";
import { Sparkline } from "@/components/ui/sparkline";
import { SectionHeader } from "@/components/ui/section-header";
import { InsightBanner } from "@/components/ui/insight-banner";
import { ChartCard } from "@/components/ui/chart-card";
import { Badge } from "@/components/ui/badge";
import { TermTooltip } from "@/components/ui/tooltip";
import { PLAIN_LANGUAGE_COPY } from "@/lib/copy";

describe("Visual Overhaul Components", () => {
  describe("StatTile", () => {
    it("renders title, big KPI numeral, and badge", () => {
      render(
        <StatTile
          title="Active employees"
          value="1,500"
          trendLabel="+8% YoY"
          trendVariant="success"
          subtitle="Validated HR baseline"
        />
      );

      expect(screen.getByText("Active employees")).toBeInTheDocument();
      expect(screen.getByText("1,500")).toBeInTheDocument();
      expect(screen.getByText("+8% YoY")).toBeInTheDocument();
      expect(screen.getByText("Validated HR baseline")).toBeInTheDocument();
    });

    it("has zero axe accessibility violations", async () => {
      const { container } = render(
        <StatTile
          title="Gender balance score"
          value="0.91"
          tooltipDefinition={PLAIN_LANGUAGE_COPY.genderBalance.tooltip}
          trendLabel="9% gap"
          trendVariant="warning"
          sparklineData={[0.85, 0.88, 0.91]}
        />
      );
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });
  });

  describe("Sparkline", () => {
    it("renders SVG with accessible role and label", () => {
      render(
        <Sparkline data={[10, 20, 15, 30]} endLabel="+15%" ariaLabel="Quarterly growth trend" />
      );

      const svg = screen.getByRole("img", { name: /quarterly growth trend/i });
      expect(svg).toBeInTheDocument();
      expect(screen.getByText("+15%")).toBeInTheDocument();
    });
  });

  describe("SectionHeader", () => {
    it("renders title and description", () => {
      render(
        <SectionHeader
          title="Departmental Representation"
          description="Comparative diversity distributions across academic faculties."
        />
      );

      expect(screen.getByText("Departmental Representation")).toBeInTheDocument();
      expect(
        screen.getByText("Comparative diversity distributions across academic faculties.")
      ).toBeInTheDocument();
    });
  });

  describe("InsightBanner", () => {
    it("renders headline and description", () => {
      render(
        <InsightBanner
          headline="Key Takeaway: Disparity Narrowed"
          description="Engineering promotion gap decreased by 2.4%."
        />
      );

      expect(screen.getByText("Key Takeaway: Disparity Narrowed")).toBeInTheDocument();
      expect(screen.getByText("Engineering promotion gap decreased by 2.4%.")).toBeInTheDocument();
    });

    it("has zero axe accessibility violations", async () => {
      const { container } = render(
        <InsightBanner
          headline="Key Takeaway: Disparity Narrowed"
          description="Engineering promotion gap decreased by 2.4%."
        />
      );
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });
  });

  describe("ChartCard", () => {
    it("renders title, takeaway, and toggles between chart and table", () => {
      render(
        <ChartCard
          title="Promotion Velocity"
          takeaway="Under-represented cohorts advance 1.4 years slower."
          tableContent={<div data-testid="table-view">Table View Content</div>}
        >
          <div data-testid="chart-view">Chart View Content</div>
        </ChartCard>
      );

      expect(screen.getByText("Promotion Velocity")).toBeInTheDocument();
      expect(
        screen.getByText("Under-represented cohorts advance 1.4 years slower.")
      ).toBeInTheDocument();
      expect(screen.getByTestId("chart-view")).toBeInTheDocument();

      // Toggle to table view
      const toggleBtn = screen.getByRole("button", { name: /view chart data as table/i });
      fireEvent.click(toggleBtn);

      expect(screen.getByTestId("table-view")).toBeInTheDocument();
    });

    it("renders suppressed privacy state properly", () => {
      render(
        <ChartCard
          title="Executive Cohort"
          takeaway="Small group suppressed."
          state="suppressed"
          suppressedCohortSize={4}
        >
          <div>Visual content</div>
        </ChartCard>
      );

      expect(screen.getByText(/protected by privacy threshold/i)).toBeInTheDocument();
      expect(screen.getByText(/consists of 4 individuals/i)).toBeInTheDocument();
    });
  });

  describe("Badge with dot", () => {
    it("renders status text and 6px indicator dot", () => {
      const { container } = render(
        <Badge variant="success" dot>
          Active Baseline
        </Badge>
      );
      expect(screen.getByText("Active Baseline")).toBeInTheDocument();
      const dot = container.querySelector(".rounded-full.bg-current");
      expect(dot).toBeInTheDocument();
    });
  });

  describe("TermTooltip", () => {
    it("renders technical term button with accessible definition", () => {
      render(
        <TermTooltip
          term="Under-represented groups (%)"
          definition={PLAIN_LANGUAGE_COPY.underRepresentedGroups.tooltip}
        />
      );

      expect(screen.getByText("Under-represented groups (%)")).toBeInTheDocument();
    });
  });
});
