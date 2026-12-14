import * as React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { axe, toHaveNoViolations } from "jest-axe";
import { PayGapDecompositionView } from "@/components/drilldown/pay-gap-decomposition-view";
import { FIXTURE_PAY_GAP_DECOMPOSITION } from "@/mocks/fixtures";

expect.extend(toHaveNoViolations);

// Mock fetch globally
global.fetch = jest.fn(() =>
  Promise.resolve({
    ok: true,
    json: () => Promise.resolve(FIXTURE_PAY_GAP_DECOMPOSITION),
  })
) as jest.Mock;

describe("PayGapDecompositionView Component", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders waterfall chart with total gap, explained, and unexplained bars", async () => {
    render(<PayGapDecompositionView dimension="gender" />);

    await waitFor(() => {
      expect(screen.getByText(/Why Is There a Pay Gap\?/i)).toBeInTheDocument();
    });

    // Verify key metrics are visible
    expect(screen.getByText(/Oaxaca-Blinder Decomposition/i)).toBeInTheDocument();
    expect(screen.getByText("Total Unadjusted Gap")).toBeInTheDocument();
    expect(screen.getByText(/Explained: Role & Department/i)).toBeInTheDocument();
    expect(screen.getByText("Unexplained Remainder")).toBeInTheDocument();
  });

  it("displays mandatory honesty disclaimer regarding discrimination", async () => {
    render(<PayGapDecompositionView dimension="gender" />);

    await waitFor(() => {
      expect(screen.getByText(/Unexplained does not mean discrimination/i)).toBeInTheDocument();
    });
  });

  it("toggles table view when 'View as Table' button is clicked", async () => {
    render(<PayGapDecompositionView dimension="gender" />);

    await waitFor(() => {
      expect(screen.getByText("View as Table")).toBeInTheDocument();
    });

    const toggleBtn = screen.getByText("View as Table");
    fireEvent.click(toggleBtn);

    // Tabular factors should now be visible
    expect(screen.getByText("Decomposition Component")).toBeInTheDocument();
    expect(screen.getByText(/Role & Department/i)).toBeInTheDocument();
    expect(screen.getByText(/Experience & Seniority/i)).toBeInTheDocument();

    // Toggle back
    fireEvent.click(screen.getByText("Waterfall"));
    expect(screen.queryByText("Decomposition Component")).not.toBeInTheDocument();
  });

  it("opens assumptions drawer and displays model diagnostics and blocked protected attributes", async () => {
    render(<PayGapDecompositionView dimension="gender" />);

    await waitFor(() => {
      expect(screen.getByText(/Methodology, Covariates & Econometric Assumptions Drawer/i)).toBeInTheDocument();
    });

    const assumptionsBtn = screen.getByText(/Methodology, Covariates & Econometric Assumptions Drawer/i);
    fireEvent.click(assumptionsBtn);

    expect(screen.getByText(/Strictly Excluded Demographic Attributes/i)).toBeInTheDocument();
    expect(screen.getByText(/Sample Headcounts/i)).toBeInTheDocument();
  });

  it("provides accessible role='img' and aria-label on waterfall visualization", async () => {
    render(<PayGapDecompositionView dimension="gender" />);

    await waitFor(() => {
      const imgRole = screen.getByRole("img", {
        name: /Oaxaca-Blinder decomposition waterfall chart/i,
      });
      expect(imgRole).toBeInTheDocument();
    });
  });

  it("has no critical axe accessibility violations", async () => {
    const { container } = render(<PayGapDecompositionView dimension="gender" />);

    await waitFor(() => {
      expect(screen.getByText(/Why Is There a Pay Gap\?/i)).toBeInTheDocument();
    });

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
