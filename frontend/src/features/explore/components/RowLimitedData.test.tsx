import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { RowLimitedData, limitedDataMessages } from "./RowLimitedData";
import { LimitedDataTip } from "./LimitedDataTip";
import { exploreCopy } from "../exploreCopy";

it("shows limited data on focus and hover using the X1 tooltip", () => {
  const missing = [exploreCopy.states.expenseMissing, exploreCopy.states.managerMissing];
  const reference = render(<LimitedDataTip missing={missing} />);
  const text = screen.getByTestId("ex-state-limited").textContent;
  reference.unmount();
  render(<RowLimitedData flags={["manager", "ter", "ter"]} />);
  const chip = screen.getByTestId("ex-state-limited");
  expect(chip.textContent).toBe(text);
  expect(chip).toHaveTextContent(exploreCopy.states.limitedData);
  fireEvent.focus(chip);
  expect(screen.getByRole("tooltip")).toHaveTextContent(missing.join(" "));
  expect(chip).toHaveAttribute("aria-describedby", screen.getByRole("tooltip").id);
  fireEvent.keyDown(chip, { key: "Escape" });
  expect(screen.queryByRole("tooltip")).toBeNull();
  fireEvent.mouseEnter(chip);
  expect(screen.getByRole("tooltip")).toHaveTextContent(missing.join(" "));
  expect(limitedDataMessages(["manager", "ter", "ter"])).toEqual(missing);
});
it("uses the unavailable sentence when holdings has no date", () => {
  render(<RowLimitedData flags={["holdings"]} />);
  fireEvent.focus(screen.getByTestId("ex-state-limited"));
  expect(screen.getByRole("tooltip")).toHaveTextContent(exploreCopy.states.holdingsUnavailable);
  expect(limitedDataMessages(["holdings", "manager", "ter"])).toEqual([
    exploreCopy.states.expenseMissing, exploreCopy.states.managerMissing, exploreCopy.states.holdingsUnavailable,
  ]);
});
it("renders nothing for unmapped codes", () => {
  const flags = ["nav", "ret_3y", "risk", "aum", "pe", "pb", "plan_unknown", "side_pocket", "future"];
  expect(limitedDataMessages(flags)).toEqual([]);
  const { container } = render(<RowLimitedData flags={flags} />);
  expect(container).toBeEmptyDOMElement();
});
it("renders nothing without flags", () => {
  expect(limitedDataMessages([])).toEqual([]);
  const { container } = render(<RowLimitedData flags={[]} />);
  expect(container).toBeEmptyDOMElement();
});
it.todo("holdings_as_of supplies a dated holdings sentence when the wrapper contract accepts it");
