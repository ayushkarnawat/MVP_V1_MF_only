import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { OverlapChip } from "./OverlapChip";

it("shows a descriptive overlap percentage", () => {
  render(<OverlapChip overlapPct="18" />);
  expect(screen.getByTestId("ex-fit-chip")).toHaveTextContent(/18%/);
  expect(screen.getByTestId("ex-fit-chip")).not.toHaveTextContent(/\b(good|bad)\b/i);
});
it("marks partial overlap without implying an exact result", () => {
  const { container, rerender } = render(<OverlapChip overlapPct="18" />);
  const exact = container.textContent;
  rerender(<OverlapChip overlapPct="18" partial />);
  expect(screen.getByTestId("ex-fit-chip")).toHaveTextContent(/18/);
  expect(container.textContent).not.toBe(exact);
});
