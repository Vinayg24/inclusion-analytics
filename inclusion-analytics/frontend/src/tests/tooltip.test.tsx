import React from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import { Tooltip } from "@/components/ui/tooltip";

describe("Tooltip component", () => {
  it("reveals tooltip content when trigger receives keyboard focus and passes jest-axe audit", async () => {
    const user = userEvent.setup();

    const { container } = render(
      <Tooltip content="Export analytics to CSV spreadsheet">
        <button type="button">Export Data</button>
      </Tooltip>
    );

    // Initial state: tooltip hidden
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();

    // Trigger focus via tab
    await user.tab();
    expect(screen.getByRole("button", { name: /export data/i })).toHaveFocus();

    // Tooltip is now visible and linked via aria-describedby
    const tooltip = screen.getByRole("tooltip");
    expect(tooltip).toBeInTheDocument();
    expect(tooltip).toHaveTextContent("Export analytics to CSV spreadsheet");

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
