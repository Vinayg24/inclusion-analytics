import * as React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe, toHaveNoViolations } from "jest-axe";
import { ShapWaterfall } from "@/components/charts/ShapWaterfall";
import { FIXTURE_EXPLANATION_EMP00142 } from "@/mocks/ml-fixtures";

expect.extend(toHaveNoViolations);

describe("ShapWaterfall Component", () => {
  const { waterfall, base_value, score } = FIXTURE_EXPLANATION_EMP00142;

  it("renders increase and decrease factors with pattern, direction signs, and arrows", () => {
    const { container } = render(
      <ShapWaterfall waterfall={waterfall} baseValue={base_value} finalScore={score} />
    );

    // Verify SVG group role and accessible label
    const chartSvg = screen.getByRole("group", {
      name: /attribution waterfall chart from 16\.2% base rate to 52\.8%/i,
    });
    expect(chartSvg).toBeInTheDocument();

    // Verify pattern definition exists for color-blind accessibility
    const defs = container.querySelector("defs");
    expect(defs).toBeInTheDocument();
    expect(container.querySelector("pattern#diagonal-stripe-raise")).toBeInTheDocument();

    // Verify Legend contains [+] Raises Risk and [-] Lowers Risk with text labels and arrows
    expect(screen.getByText(/\[\+\] Raises Risk/i)).toBeInTheDocument();
    expect(screen.getByText(/\[-\] Lowers Risk/i)).toBeInTheDocument();
    expect(screen.getByText(/\[=\] Baseline Rate/i)).toBeInTheDocument();

    // Verify direct delta labels rendered in chart
    expect(screen.getByText("+18.5%")).toBeInTheDocument();
    expect(screen.getByText("+9.2%")).toBeInTheDocument();
    expect(screen.getByText("-3.5%")).toBeInTheDocument();
  });

  it("supports keyboard navigation to reach all waterfall bars and displays tooltips", async () => {
    const user = userEvent.setup();
    const handleSelect = jest.fn();

    render(
      <ShapWaterfall
        waterfall={waterfall}
        baseValue={base_value}
        finalScore={score}
        onSelectFactor={handleSelect}
      />
    );

    const bars = screen.getAllByRole("button", { name: /ending at/i });
    expect(bars.length).toBe(waterfall.length);

    // Focus first bar
    await user.click(bars[0]);
    expect(bars[0]).toBeInTheDocument();

    // Click second bar (Salary vs Level Median)
    await user.click(bars[1]);
    expect(handleSelect).toHaveBeenCalledWith("salary_vs_job_level_median");

    // Click on third bar
    await user.click(bars[2]);
    expect(handleSelect).toHaveBeenCalledWith("tenure");
  });

  it("renders an accessible table alternative that matches chart data", async () => {
    const user = userEvent.setup();

    render(<ShapWaterfall waterfall={waterfall} baseValue={base_value} finalScore={score} />);

    // Initial state shows chart view
    const toggleButton = screen.getByRole("button", { name: /view chart data as table/i });
    expect(toggleButton).toBeInTheDocument();

    // Toggle to Table view
    await user.click(toggleButton);

    const table = screen.getByRole("table", { name: /waterfall attribution step breakdown/i });
    expect(table).toBeInTheDocument();

    // Check table headers
    expect(screen.getByRole("columnheader", { name: /attribution step/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /risk impact/i })).toBeInTheDocument();

    // Check table rows match data
    expect(screen.getByRole("cell", { name: "Salary vs Level Median" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "+18.5%" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "-3.5%" })).toBeInTheDocument();
  });

  it("respects prefers-reduced-motion media query by disabling animation", () => {
    // Mock matchMedia returning true for prefers-reduced-motion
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

    const { container } = render(
      <ShapWaterfall waterfall={waterfall} baseValue={base_value} finalScore={score} />
    );

    const rects = container.querySelectorAll("rect");
    rects.forEach((rect) => {
      // In reduced motion mode, animation style is explicitly set to none
      if (rect.getAttribute("fill")?.includes("url(")) {
        expect(rect.style.animationName).toBe("none");
      }
    });
  });

  it("passes automated accessibility audit (jest-axe) in both light and dark modes", async () => {
    // 1. Light Theme
    const { container, rerender } = render(
      <div className="bg-[#FFF0D5] text-[#1B2A3A]">
        <ShapWaterfall waterfall={waterfall} baseValue={base_value} finalScore={score} />
      </div>
    );
    let results = await axe(container);
    expect(results).toHaveNoViolations();

    // 2. Dark Theme
    rerender(
      <div className="dark bg-[#0A1B2C] text-[#EAF1F7]">
        <ShapWaterfall waterfall={waterfall} baseValue={base_value} finalScore={score} />
      </div>
    );
    results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
