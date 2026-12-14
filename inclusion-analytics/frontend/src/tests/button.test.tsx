import React from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import { Button } from "@/components/ui/button";

describe("Button component", () => {
  it("renders correctly and passes automated accessibility audit (jest-axe)", async () => {
    const { container } = render(<Button variant="primary">Confirm Action</Button>);
    expect(screen.getByRole("button", { name: /confirm action/i })).toBeInTheDocument();

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("disables the button and sets aria-busy when loading", async () => {
    render(
      <Button isLoading loadingText="Saving changes...">
        Save
      </Button>
    );
    const button = screen.getByRole("button", { name: /saving changes/i });

    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");
  });

  it("handles keyboard activation via Enter and Space keys", async () => {
    const handleClick = jest.fn();
    const user = userEvent.setup();

    render(<Button onClick={handleClick}>Submit</Button>);
    const button = screen.getByRole("button", { name: /submit/i });

    button.focus();
    expect(button).toHaveFocus();

    await user.keyboard("{Enter}");
    expect(handleClick).toHaveBeenCalledTimes(1);

    await user.keyboard(" ");
    expect(handleClick).toHaveBeenCalledTimes(2);
  });
});
