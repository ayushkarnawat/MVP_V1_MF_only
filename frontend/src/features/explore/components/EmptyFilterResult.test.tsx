import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { EmptyFilterResult } from "./EmptyFilterResult";
import { exploreCopy } from "../exploreCopy";

it("shows the empty filter result and delegates reset and focus to the parent", () => {
  const filter = document.createElement("button");
  document.body.append(filter);
  const onReset = vi.fn(() => filter.focus());
  render(<EmptyFilterResult onReset={onReset} />);
  const block = screen.getByTestId("ex-state-empty-filter");
  expect(block).toHaveTextContent(exploreCopy.states.emptyFilterTitle);
  expect(block).toHaveTextContent(exploreCopy.states.emptyFilterDescription);
  expect(block).toHaveTextContent(exploreCopy.states.emptyFilterHint);
  const reset = screen.getByTestId("ex-state-reset");
  expect(reset).toHaveRole("button");
  expect(reset).toHaveAccessibleName(exploreCopy.states.resetFilters);
  fireEvent.click(reset);
  expect(onReset).toHaveBeenCalledExactlyOnceWith();
  expect(filter).toHaveFocus();
  filter.remove();
});
