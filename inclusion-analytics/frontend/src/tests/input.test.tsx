import React from "react";
import { render, screen } from "@testing-library/react";
import { axe } from "jest-axe";
import { Input } from "@/components/ui/input";

describe("Input component", () => {
  it("associates the label with the input element and passes jest-axe audit", async () => {
    const { container } = render(
      <Input label="Institutional Email" placeholder="name@institution.edu" required />
    );

    const input = screen.getByLabelText(/institutional email/i);
    expect(input).toBeInTheDocument();
    expect(input).toHaveAttribute("required");

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("links error message to input via aria-describedby and sets aria-invalid", async () => {
    const errorText = "Please enter a valid academic domain email.";
    render(<Input label="Work Email" error={errorText} defaultValue="invalid-email" />);

    const input = screen.getByLabelText(/work email/i);
    expect(input).toHaveAttribute("aria-invalid", "true");

    const describedById = input.getAttribute("aria-describedby");
    expect(describedById).toBeTruthy();

    const errorElement = screen.getByRole("alert");
    expect(errorElement).toHaveAttribute("id", describedById);
    expect(errorElement).toHaveTextContent(errorText);
  });
});
