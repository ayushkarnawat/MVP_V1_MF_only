import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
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

const missing = [copy.states.expenseMissing];

it("returns nothing when no data is missing", () => {
  const { container } = render(<LimitedDataTip missing={[]} />);
  expect(container).toBeEmptyDOMElement();
});

it("stays open while the pointer moves from the trigger onto the tip (WCAG 1.4.13 hoverable)", () => {
  render(<LimitedDataTip missing={missing} />);
  const trigger = screen.getByTestId("ex-state-limited");
  fireEvent.mouseOver(trigger);
  const tip = screen.getByRole("tooltip");
  fireEvent.mouseOut(trigger, { relatedTarget: tip });
  fireEvent.mouseOver(tip, { relatedTarget: trigger });
  expect(screen.getByRole("tooltip")).toBeInTheDocument();
  fireEvent.mouseOut(tip, { relatedTarget: document.body });
  expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
});

it("closes on Escape while focus is anywhere in the wrapper, not just the trigger", () => {
  render(<LimitedDataTip missing={missing} />);
  fireEvent.focus(screen.getByTestId("ex-state-limited"));
  expect(screen.getByRole("tooltip")).toBeInTheDocument();
  fireEvent.keyDown(document.body, { key: "Escape" });
  expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
});

it("keeps the tip when focus moves inside the wrapper and closes when it leaves", () => {
  render(<LimitedDataTip missing={missing} />);
  const trigger = screen.getByTestId("ex-state-limited");
  fireEvent.focus(trigger);
  const tip = screen.getByRole("tooltip");
  fireEvent.blur(trigger, { relatedTarget: tip });
  expect(screen.getByRole("tooltip")).toBeInTheDocument();
  fireEvent.blur(trigger, { relatedTarget: document.body });
  expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
});

it("uses the wider token-based max width", () => {
  render(<LimitedDataTip missing={missing} />);
  fireEvent.focus(screen.getByTestId("ex-state-limited"));
  expect(screen.getByRole("tooltip")).toHaveStyle({ maxWidth: "calc(var(--space-16) * 4)" });
});

it("aligns the tip to the right edge when it would run off the viewport", () => {
  const spy = vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockReturnValue({
    x: 0, y: 0, top: 0, left: 0, bottom: 20, width: 300, height: 20, right: window.innerWidth + 50, toJSON: () => ({}),
  });
  try {
    render(<LimitedDataTip missing={missing} />);
    fireEvent.focus(screen.getByTestId("ex-state-limited"));
    const popover = screen.getByTestId("ex-state-limited-popover");
    expect(popover.style.right).toBe("0px");
    expect(popover.style.left).toBe("");
  } finally {
    spy.mockRestore();
  }
});

it("keeps the default left alignment when the tip fits", () => {
  render(<LimitedDataTip missing={missing} />);
  fireEvent.focus(screen.getByTestId("ex-state-limited"));
  expect(screen.getByTestId("ex-state-limited-popover").style.left).toBe("0px");
});
