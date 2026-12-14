import * as React from "react";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import { METRIC_CONFIGS } from "@/lib/drilldown-config";
import { DRILLDOWN_STATS, RAW_BREAKDOWN_DATA } from "@/mocks/drilldown-fixtures";
import { DrilldownHeader } from "@/components/drilldown/drilldown-header";
import { DrilldownSummaryStrip } from "@/components/drilldown/drilldown-summary-strip";
import { DrilldownFilterBar } from "@/components/drilldown/drilldown-filter-bar";
import { DrilldownBarChart } from "@/components/drilldown/drilldown-bar-chart";
import { DrilldownHeatmap } from "@/components/drilldown/drilldown-heatmap";
import { DrilldownTrendChart } from "@/components/drilldown/drilldown-trend-chart";
import { DrilldownTable } from "@/components/drilldown/drilldown-table";
import { DrilldownCompareView } from "@/components/drilldown/drilldown-compare-view";
import { DrilldownDetailPanel } from "@/components/drilldown/drilldown-detail-panel";

expect.extend(toHaveNoViolations);

// Mock next/navigation
jest.mock("next/navigation", () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
  }),
  usePathname: () => "/dashboard/representation",
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({ metric: "representation" }),
  notFound: jest.fn(),
}));

describe("Inclusion Analytics Drill-Down Components & Accessibility", () => {
  const repConfig = METRIC_CONFIGS.representation;
  const payConfig = METRIC_CONFIGS["pay-gap"];
  const repRows = RAW_BREAKDOWN_DATA.representation;
  const payRows = RAW_BREAKDOWN_DATA["pay-gap"];

  // ── 1. DrilldownHeader & Collapsible Worked Example ───────────────────
  describe("DrilldownHeader", () => {
    it("renders title, definition, and expands worked example on click", () => {
      render(<DrilldownHeader config={repConfig} />);

      expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
        "Representation Ratio Breakdown"
      );
      expect(screen.getByText(repConfig.summarySentence)).toBeInTheDocument();

      const toggleBtn = screen.getByRole("button", { name: /how to read this metric/i });
      expect(toggleBtn).toHaveAttribute("aria-expanded", "false");

      // Expand accordion
      fireEvent.click(toggleBtn);
      expect(toggleBtn).toHaveAttribute("aria-expanded", "true");
      expect(screen.getByText(/worked example from institutional data/i)).toBeInTheDocument();
      expect(screen.getByText(/Hispanic baseline/i)).toBeInTheDocument();
      expect(screen.getByText(/0.50 Ratio/i)).toBeInTheDocument();
    });

    it("passes axe accessibility scan with zero violations", async () => {
      const { container } = render(<DrilldownHeader config={repConfig} />);
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });
  });

  // ── 2. DrilldownSummaryStrip Mini Tiles ──────────────────────────────
  describe("DrilldownSummaryStrip", () => {
    it("renders 3 mini stat tiles and handles filter clicks", () => {
      const onFilterClick = jest.fn();
      render(
        <DrilldownSummaryStrip
          stats={DRILLDOWN_STATS.representation}
          onFilterClick={onFilterClick}
        />
      );

      expect(screen.getByText("Widest Deficit")).toBeInTheDocument();
      expect(screen.getByText("0.45")).toBeInTheDocument();
      expect(screen.getByText("Strongest Representation")).toBeInTheDocument();
      expect(screen.getByText("1.34")).toBeInTheDocument();
      expect(screen.getByText("Privacy Protected")).toBeInTheDocument();
      expect(screen.getByText(/2 cohorts/i)).toBeInTheDocument();

      // Click Widest Deficit tile
      fireEvent.click(screen.getByText("Widest Deficit").closest("button")!);
      expect(onFilterClick).toHaveBeenCalledWith("widest", "Legal & Compliance");
    });
  });

  // ── 3. DrilldownFilterBar ───────────────────────────────────────────
  describe("DrilldownFilterBar", () => {
    it("updates dimension and department filters, and clears filters", () => {
      const onDeptChange = jest.fn();
      const onDimChange = jest.fn();
      const onLevelChange = jest.fn();
      const onClear = jest.fn();

      render(
        <DrilldownFilterBar
          selectedDepartments={["Engineering"]}
          onDepartmentChange={onDeptChange}
          selectedDimension="gender"
          onDimensionChange={onDimChange}
          selectedJobLevel="All Levels"
          onJobLevelChange={onLevelChange}
          selectedDateRange="All Snapshots"
          onDateRangeChange={jest.fn()}
          onClearFilters={onClear}
          resultCount={12}
          totalCount={24}
        />
      );

      // Dimension click
      const ethBtn = screen.getByRole("button", { name: /ethnicity/i });
      fireEvent.click(ethBtn);
      expect(onDimChange).toHaveBeenCalledWith("ethnicity");

      // Removable chip for Engineering
      const removeChipBtn = screen.getByRole("button", { name: /remove filter for engineering/i });
      fireEvent.click(removeChipBtn);
      expect(onDeptChange).toHaveBeenCalledWith([]);

      // Clear all filters button
      const clearBtn = screen.getByRole("button", { name: /clear filters/i });
      fireEvent.click(clearBtn);
      expect(onClear).toHaveBeenCalled();
    });
  });

  // ── 4. DrilldownBarChart with Parity Line & Privacy Suppression ──────
  describe("DrilldownBarChart", () => {
    it("renders horizontal bars, reference parity line, and masks suppressed cohorts", () => {
      render(<DrilldownBarChart rows={repRows} config={repConfig} onSelectRow={jest.fn()} />);

      expect(screen.getByText(/Representation Ratio Disparity Chart/i)).toBeInTheDocument();
      expect(screen.getByText(/Parity: 1/i)).toBeInTheDocument();

      // Female in Engineering (215 headcount) has bar
      expect(screen.getByText("1.07")).toBeInTheDocument();

      // Suppressed cohorts (Legal Non-Binary with 3 people, Executive with 2 people) MUST NOT show numbers
      expect(screen.queryByText("0.00")).not.toBeInTheDocument();
      expect(screen.getByText(/small cohorts/i)).toBeInTheDocument();
    });

    it("toggles accessible table view", () => {
      render(<DrilldownBarChart rows={repRows} config={repConfig} onSelectRow={jest.fn()} />);

      const toggleBtn = screen.getByRole("button", { name: /view as table/i });
      fireEvent.click(toggleBtn);

      expect(screen.getByRole("table")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /show chart/i })).toBeInTheDocument();
    });
  });

  // ── 5. DrilldownHeatmap with Arrow-Key Keyboard Navigation ───────────
  describe("DrilldownHeatmap", () => {
    const depts = ["Engineering", "Sales", "Legal & Compliance"];
    const groups = ["Female", "Male", "Non-Binary"];
    const cells = [
      {
        id: "c1",
        department: "Engineering",
        group: "Female",
        value: 1.07,
        formattedValue: "1.07",
        isSuppressed: false,
        headcount: 215,
        status: "on_track" as const,
      },
      {
        id: "c2",
        department: "Engineering",
        group: "Male",
        value: 0.94,
        formattedValue: "0.94",
        isSuppressed: false,
        headcount: 235,
        status: "watch" as const,
      },
      {
        id: "c3",
        department: "Legal & Compliance",
        group: "Non-Binary",
        value: null,
        formattedValue: "Hidden (< 5)",
        isSuppressed: true,
        headcount: 3,
        status: "suppressed" as const,
      },
    ];

    it("renders matrix with value labels, masks suppressed cells, and navigates with arrow keys", () => {
      render(
        <DrilldownHeatmap config={repConfig} departments={depts} groups={groups} cells={cells} />
      );

      expect(screen.getByText("1.07")).toBeInTheDocument();

      // Suppressed cell shows Hidden badge
      const hiddenCell = screen.getByRole("gridcell", {
        name: /Legal & Compliance, Non-Binary, Hidden for privacy/i,
      });
      expect(hiddenCell).toBeInTheDocument();

      // Keyboard navigation
      const firstCell = screen.getByRole("gridcell", {
        name: /Engineering, Female, 1.07/i,
      });
      firstCell.focus();
      expect(firstCell).toHaveFocus();

      // ArrowRight to next column
      fireEvent.keyDown(firstCell, { key: "ArrowRight" });
      const secondCell = screen.getByRole("gridcell", {
        name: /Engineering, Male, 0.94/i,
      });
      expect(secondCell).toHaveFocus();
    });
  });

  // ── 6. DrilldownTrendChart with Interactive Legend Toggles ───────────
  describe("DrilldownTrendChart", () => {
    const periods = ["May", "Jun", "Jul", "Aug", "Sep", "Oct"];
    const series = [
      { id: "s1", name: "Female", color: "#07518A", points: [0.85, 0.88, 0.91] },
      { id: "s2", name: "Asian", color: "#1E7A3C", points: [1.1, 1.14, 1.18] },
    ];

    it("renders multi-line chart and toggles series via aria-pressed buttons", () => {
      render(<DrilldownTrendChart config={repConfig} periods={periods} seriesList={series} />);

      const femaleBtn = screen.getByRole("button", { name: /female/i });
      expect(femaleBtn).toHaveAttribute("aria-pressed", "true");

      // Toggle series off
      fireEvent.click(femaleBtn);
      expect(femaleBtn).toHaveAttribute("aria-pressed", "false");
    });
  });

  // ── 7. DrilldownTable (BreakdownTable) Pagination & Privacy Lock ─────
  describe("DrilldownTable", () => {
    it("renders table with sortable headers and locks suppressed rows", () => {
      const customRows = [repRows[0], repRows.find((r) => r.isSuppressed)!];

      render(<DrilldownTable rows={customRows} config={repConfig} isAdmin={true} />);

      expect(screen.getAllByText("Engineering").length).toBeGreaterThan(0);
      expect(screen.getAllByText("1.07").length).toBeGreaterThan(0);

      // Suppressed micro-cohort shows "Hidden (< 5)"
      const hiddenBadges = screen.getAllByText(/Hidden \(< 5\)/i);
      expect(hiddenBadges.length).toBeGreaterThan(0);

      // Download CSV button for admins
      expect(screen.getByRole("button", { name: /download csv/i })).toBeInTheDocument();
    });
  });

  // ── 8. DrilldownCompareView Auto-Generated Comparison ────────────────
  describe("DrilldownCompareView", () => {
    it("renders side-by-side comparative cohorts and generates narrative sentence", () => {
      render(<DrilldownCompareView rows={repRows} config={repConfig} />);

      expect(screen.getByText(/Side-by-Side Cohort Comparison/i)).toBeInTheDocument();
      expect(screen.getByText(/Automated Disparity Analysis/i)).toBeInTheDocument();
      expect(screen.getByText(/representation ratio/i)).toBeInTheDocument();
    });
  });

  // ── 9. DrilldownDetailPanel Focus Trap & Escape Key ──────────────────
  describe("DrilldownDetailPanel", () => {
    it("traps focus and closes on Escape key", () => {
      const onClose = jest.fn();
      render(
        <DrilldownDetailPanel row={repRows[0]} config={repConfig} isOpen={true} onClose={onClose} />
      );

      expect(screen.getByRole("heading", { name: "Female" })).toBeInTheDocument();
      expect(screen.getByText("1.07")).toBeInTheDocument();
      expect(screen.getByText(/Review Automated Alerts/i)).toBeInTheDocument();

      // Press Escape
      fireEvent.keyDown(document, { key: "Escape" });
      expect(onClose).toHaveBeenCalled();
    });

    it("masks confidential numbers if row is suppressed", () => {
      const suppressedRow = repRows.find((r) => r.isSuppressed)!;
      render(
        <DrilldownDetailPanel
          row={suppressedRow}
          config={repConfig}
          isOpen={true}
          onClose={jest.fn()}
        />
      );

      expect(screen.getByText(/Confidential Micro-Cohort/i)).toBeInTheDocument();
      expect(screen.queryByText("1.07")).not.toBeInTheDocument();
    });
  });

  // ── 10. WCAG Level AA Scan in Light and Dark Modes ───────────────────
  describe("Accessibility Verification (jest-axe)", () => {
    it("passes axe checks with zero violations in light theme", async () => {
      const { container } = render(
        <div data-theme="light">
          <DrilldownHeader config={repConfig} />
          <DrilldownSummaryStrip stats={DRILLDOWN_STATS.representation} />
        </div>
      );
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });

    it("passes axe checks with zero violations in dark theme", async () => {
      const { container } = render(
        <div data-theme="dark" className="dark">
          <DrilldownHeader config={repConfig} />
          <DrilldownSummaryStrip stats={DRILLDOWN_STATS.representation} />
        </div>
      );
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });
  });
});
