import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { DEFAULT_SCREENER_FILTERS as defaults, type ScreenerFilterValues } from "../screenerFilters";
import { ScreenerFilters } from "./ScreenerFilters";

const categories = [{ value: "flexi_cap", label: "Flexi Cap" }];
const amcs = [{ value: "meridian", label: "Example Mutual Fund" }];
function setup(value: ScreenerFilterValues = { ...defaults }) {
  const onChange = vi.fn();
  const view = render(<ScreenerFilters value={value} onChange={onChange} categories={categories} amcs={amcs} />);
  return { ...view, onChange };
}

it("renders every labelled control with current values and null sliders at the off end", () => {
  const { rerender, onChange } = setup();
  expect(screen.getByTestId("ex-screen-filters")).toHaveAttribute("role", "group");
  expect(screen.getByRole("group", { name: "Filters" })).toBeInTheDocument();
  for (const label of ["Category", "Fund house", "History", "Risk"]) expect(screen.getByRole("combobox", { name: label })).toHaveValue("");
  expect(screen.getByRole("button", { name: "Direct" })).toHaveAttribute("aria-pressed", "true");
  for (const [label, value] of [["Fund size", "0"], ["Expense ratio", "2.5"], ["3Y return", "0"]]) expect(screen.getByRole("slider", { name: label })).toHaveValue(value);
  expect(screen.getAllByRole("status").map(output => output.textContent)).toEqual(["Any", "Any", "Any"]);
  for (const label of ["Fund size", "Expense ratio", "3Y return"]) expect(screen.getByRole("slider", { name: label })).toHaveAttribute("aria-valuetext", "Any");
  rerender(<ScreenerFilters value={{ ...defaults, category: "flexi_cap", amc: "meridian", plan: "regular", historyMin: 3, risk: "high", sizeMin: "1000", costMax: "1.0", ret3yMin: "15" }} onChange={onChange} categories={categories} amcs={amcs} />);
  for (const [label, value] of [["Category", "flexi_cap"], ["Fund house", "meridian"], ["History", "3"], ["Risk", "high"]]) expect(screen.getByRole("combobox", { name: label })).toHaveValue(value);
  for (const [label, value] of [["Fund size", "1000"], ["Expense ratio", "1.0"], ["3Y return", "15"]]) expect(screen.getByRole("slider", { name: label })).toHaveValue(value);
  expect(screen.getByRole("button", { name: "Regular" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getAllByRole("status").map(output => output.textContent)).toEqual(["₹1,000 Cr and above", "up to 1.0%", "15% and above"]);
  expect(["Fund size", "Expense ratio", "3Y return"].map(label => screen.getByRole("slider", { name: label }).getAttribute("aria-valuetext"))).toEqual(["₹1,000 Cr and above", "up to 1.0%", "15% and above"]);
});
it("emits category and fund house choices and null for Any", () => {
  const { onChange } = setup({ ...defaults, category: "flexi_cap", amc: "meridian" });
  for (const [label, key, selected] of [["Category", "category", "flexi_cap"], ["Fund house", "amc", "meridian"]] as const) {
    fireEvent.change(screen.getByLabelText(label), { target: { value: "" } });
    expect(onChange).toHaveBeenLastCalledWith({ ...defaults, category: "flexi_cap", amc: "meridian", [key]: null });
    fireEvent.change(screen.getByLabelText(label), { target: { value: selected } });
    expect(onChange).toHaveBeenLastCalledWith({ ...defaults, category: "flexi_cap", amc: "meridian", [key]: selected });
  }
});
it("emits regular from the plan chip and nothing from the pressed chip", () => {
  const { onChange } = setup();
  fireEvent.click(screen.getByRole("button", { name: "Direct" })); expect(onChange).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Regular" })); expect(onChange).toHaveBeenCalledTimes(1); expect(onChange).toHaveBeenLastCalledWith({ ...defaults, plan: "regular" });
});
it("emits each slider's string value and null at its off end", () => {
  const value = { ...defaults, sizeMin: "500", costMax: "1.0", ret3yMin: "1" };
  const { onChange } = setup(value);
  for (const [label, key, selected, off] of [["Fund size", "sizeMin", "1000", "0"], ["Expense ratio", "costMax", "1.5", "2.5"], ["3Y return", "ret3yMin", "15", "0"]] as const) {
    fireEvent.change(screen.getByLabelText(label), { target: { value: selected } });
    expect(onChange).toHaveBeenLastCalledWith({ ...value, [key]: selected });
    fireEvent.change(screen.getByLabelText(label), { target: { value: off } });
    expect(onChange).toHaveBeenLastCalledWith({ ...value, [key]: null });
  }
});
it("emits history as a number and Any as null", () => {
  const { onChange } = setup({ ...defaults, historyMin: 1 });
  expect(within(screen.getByLabelText("History")).getAllByRole("option").map(option => option.textContent)).toEqual(["Any", "More than 1 year", "More than 3 years", "More than 5 years", "More than 10 years"]);
  fireEvent.change(screen.getByLabelText("History"), { target: { value: "3" } }); expect(onChange).toHaveBeenLastCalledWith({ ...defaults, historyMin: 3 });
  fireEvent.change(screen.getByLabelText("History"), { target: { value: "" } }); expect(onChange).toHaveBeenLastCalledWith(defaults);
});
it("emits risk bands and Any as null", () => {
  const { onChange } = setup({ ...defaults, risk: "high" });
  expect(within(screen.getByLabelText("Risk")).getAllByRole("option").map(option => option.textContent)).toEqual(["Any", "Low", "Moderate", "High"]);
  for (const risk of ["low", "moderate", "high", ""] as const) {
    fireEvent.change(screen.getByLabelText("Risk"), { target: { value: risk } });
    expect(onChange).toHaveBeenLastCalledWith({ ...defaults, risk: risk || null });
  }
});
it("resets to defaults and disables reset when already at defaults", () => {
  const { onChange, rerender } = setup({ ...defaults, plan: "regular" });
  fireEvent.click(screen.getByRole("button", { name: "Reset" })); expect(onChange).toHaveBeenCalledTimes(1); expect(onChange).toHaveBeenLastCalledWith(defaults);
  rerender(<ScreenerFilters value={{ ...defaults }} onChange={onChange} categories={categories} amcs={amcs} />);
  expect(screen.getByTestId("ex-screen-filter-reset")).toBeDisabled();
});
it("never mutates the input object", () => {
  const value = Object.freeze({ ...defaults }); const { onChange } = setup(value);
  fireEvent.change(screen.getByLabelText("Category"), { target: { value: "flexi_cap" } });
  expect(value).toEqual(defaults); expect(onChange.mock.calls[0][0]).not.toBe(value);
});
it("keeps only Any in category and fund house when there are no options", () => {
  render(<ScreenerFilters value={defaults} onChange={vi.fn()} categories={[]} amcs={[]} />);
  for (const label of ["Category", "Fund house"]) expect(within(screen.getByLabelText(label)).getAllByRole("option").map(option => option.textContent)).toEqual(["Any"]);
});
it("gives every control its visible label as its accessible name", () => {
  setup();
  for (const [id, label] of [["category", "Category"], ["amc", "Fund house"], ["history", "History"], ["risk", "Risk"], ["size", "Fund size"], ["cost", "Expense ratio"], ["ret3y", "3Y return"]]) expect(screen.getByTestId(`ex-screen-filter-${id}`)).toHaveAccessibleName(label);
  expect(screen.getByTestId("ex-chips")).toHaveAccessibleName("Plan");
});
it("does not emit on render", () => { expect(setup().onChange).not.toHaveBeenCalled(); });
