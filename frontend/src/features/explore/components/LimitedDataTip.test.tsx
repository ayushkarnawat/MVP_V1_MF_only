import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { exploreCopy as copy } from "../exploreCopy";
import { LimitedDataTip } from "./LimitedDataTip";

it("explains limited data on focus and hover and closes with Escape", () => {
  const missing = [copy.states.expenseMissing, copy.states.managerMissing, copy.states.holdingsAsOf.replace("{date}", "31 Aug")];
  render(<LimitedDataTip missing={missing} />);
  const trigger = screen.getByTestId("ex-state-limited");
  expect(trigger).toHaveTextContent(copy.states.limitedData);
  expect(trigger.tabIndex).toBeGreaterThanOrEqual(0);
  fireEvent.focus(trigger);
  expect(screen.getByRole("tooltip")).toHaveTextContent(missing.join(" "));
  expect(trigger).toHaveAttribute("aria-describedby", screen.getByRole("tooltip").id);
  fireEvent.keyDown(trigger, { key: "Escape" });
  expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
  fireEvent.blur(trigger);
  fireEvent.mouseEnter(trigger);
  expect(screen.getByRole("tooltip")).toHaveTextContent(missing.join(" "));
});
