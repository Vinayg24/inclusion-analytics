import React from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "jest-axe";
import { Modal } from "@/components/ui/modal";

describe("Modal / Dialog component", () => {
  it("renders with accessible dialog role and passes jest-axe audit", async () => {
    const { container } = render(
      <Modal
        isOpen={true}
        onClose={jest.fn()}
        title="Dataset Ingestion Settings"
        description="Configure upload options"
      >
        <p>Modal body content</p>
      </Modal>
    );

    const dialog = screen.getByRole("dialog");
    expect(dialog).toBeInTheDocument();
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(screen.getByText("Dataset Ingestion Settings")).toBeInTheDocument();

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it("calls onClose when ESC key is pressed", async () => {
    const handleClose = jest.fn();
    const user = userEvent.setup();

    render(
      <Modal isOpen={true} onClose={handleClose} title="Test Modal">
        <button type="button">Inside Button</button>
      </Modal>
    );

    await user.keyboard("{Escape}");
    expect(handleClose).toHaveBeenCalledTimes(1);
  });
});
