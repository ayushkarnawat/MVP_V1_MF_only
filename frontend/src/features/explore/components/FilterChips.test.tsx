import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { FilterChips } from "./FilterChips";

const options = [{ value: "direct", label: "Direct" }, { value: "regular", label: "Regular" }, { value: "other", label: "Other" }];

it("renders a named group of native buttons in option order with selected states", () => {
  render(<FilterChips options={options} value={["regular"]} onChange={vi.fn()} ariaLabel="Plan" />);
  expect(screen.getByRole("group", { name: "Plan" })).toBe(screen.getByTestId("ex-chips"));
  expect(screen.getAllByRole("button").map(button => button.textContent)).toEqual(options.map(option => option.label));
  for (const option of options) {
    const button = screen.getByTestId(`ex-chip-${option.value}`);
    expect(button).toHaveAttribute("type", "button");
    expect(button).toHaveAttribute("aria-pressed", String(option.value === "regular"));
  }
});

it("adds and removes selections in option order", () => {
  const onChange = vi.fn();
  const view = render(<FilterChips options={options} value={["other", "regular"]} onChange={onChange} ariaLabel="Plan" />);
  fireEvent.click(screen.getByTestId("ex-chip-direct"));
  expect(onChange).toHaveBeenLastCalledWith(["direct", "regular", "other"]);
  view.rerender(<FilterChips options={options} value={["other", "direct", "regular"]} onChange={onChange} ariaLabel="Plan" />);
  fireEvent.click(screen.getByTestId("ex-chip-regular"));
  expect(onChange).toHaveBeenLastCalledWith(["direct", "other"]);
});

it("replaces an exclusive selection and never turns the selected choice off", () => {
  const onChange = vi.fn();
  render(<FilterChips options={options} value={["direct"]} onChange={onChange} ariaLabel="Plan" exclusive />);
  fireEvent.click(screen.getByTestId("ex-chip-direct"));
  expect(onChange).not.toHaveBeenCalled();
  fireEvent.click(screen.getByTestId("ex-chip-regular"));
  expect(onChange).toHaveBeenCalledExactlyOnceWith(["regular"]);
});

it("keeps an empty group when there are no options", () => {
  render(<FilterChips options={[]} value={[]} onChange={vi.fn()} ariaLabel="Plan" />);
  expect(within(screen.getByRole("group", { name: "Plan" })).queryAllByRole("button")).toEqual([]);
});
