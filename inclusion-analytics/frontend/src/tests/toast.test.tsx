import React from "react";
import { act, render, screen } from "@testing-library/react";
import { axe } from "jest-axe";
import { ToastContainer } from "@/components/feedback/toast";
import { toast } from "@/hooks/use-toast";

describe("Toast component & notification system", () => {
  it("renders with aria-live='polite' and passes jest-axe audit", async () => {
    const { container } = render(<ToastContainer />);

    act(() => {
      toast.success("Dataset successfully validated.", "Ingestion Complete");
    });

    const region = screen.getByRole("region", { name: /notifications/i });
    expect(region).toHaveAttribute("aria-live", "polite");

    expect(screen.getByText("Ingestion Complete")).toBeInTheDocument();
    expect(screen.getByText("Dataset successfully validated.")).toBeInTheDocument();

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });
});
