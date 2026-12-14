import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import fixture from "../fixtures/holdings_months.json";
import type { HoldingsMonths, MonthRef } from "../types";
import { MonthPicker, monthLabel } from "./MonthPicker";

const months = (fixture as HoldingsMonths).months;
const mount = (onChange = vi.fn(), value = months[0].month) => {
  render(<MonthPicker months={months} value={value} onChange={onChange} />);
  return onChange;
};
it("binds the visible label to the accessible combobox", () => {
  mount();
  expect(screen.getByLabelText("Month")).toBe(screen.getByRole("combobox", { name: (n: string) => n === "Month" }));
});
it("keeps options in the supplied order with their month and reason texts", () => {
  mount();
  const options = screen.getAllByRole("option") as HTMLOptionElement[];
  expect(options.map(option => option.value)).toEqual(months.map(month => month.month));
  expect(options.map(option => option.textContent)).toEqual(months.map(month => month.held ? monthLabel(month.month) : `${monthLabel(month.month)}, ${month.reason === "before_history_start" ? "before our records start" : "not published by the fund house"}`));
});
it("enables held months and disables both not-held reasons", () => {
  mount();
  const options = screen.getAllByRole("option") as HTMLOptionElement[];
  months.forEach((month, index) => expect(options[index].disabled).toBe(!month.held));
  for (const reason of ["before_history_start", "not_disclosed"]) expect(months.some(month => month.reason === reason)).toBe(true);
});
it("emits the ISO value when the user chooses a held month", () => {
  const onChange = mount();
  const chosen = months.filter(month => month.held)[1];
  fireEvent.change(screen.getByTestId("ex-month-picker"), { target: { value: chosen.month } });
  expect(onChange).toHaveBeenCalledTimes(1);
  expect(onChange).toHaveBeenCalledWith(chosen.month);
});
it("does not emit on render", () => { expect(mount()).not.toHaveBeenCalled(); });
it("is keyboard focusable", () => {
  mount();
  const select = screen.getByRole("combobox");
  expect(select.tabIndex).toBeGreaterThanOrEqual(0);
  select.focus();
  expect(select).toHaveFocus();
});
it("labels January, September and December without locale variations", () => {
  expect(["2026-01-01", "2026-09-01", "2026-12-01"].map(monthLabel)).toEqual(["Jan 2026", "Sep 2026", "Dec 2026"]);
});
it("renders the backend holdings-months fixture", () => { mount(); expect(screen.getAllByRole("option")).toHaveLength(months.length); });
it("supports a custom label", () => {
  render(<MonthPicker months={months} value={months[0].month} onChange={vi.fn()} label="Disclosure month" />);
  expect(screen.getByRole("combobox", { name: (n: string) => n === "Disclosure month" })).toBeInTheDocument();
});
it("preserves an absent controlled value without correcting or emitting it", () => {
  const onChange = vi.fn();
  const { rerender } = render(<MonthPicker months={months} value="2000-01-01" onChange={onChange} />);
  expect(onChange).not.toHaveBeenCalled();
  const restored: MonthRef = { month: "2000-01-01", held: true, source: "history", reason: null };
  rerender(<MonthPicker months={[...months, restored]} value="2000-01-01" onChange={onChange} />);
  expect(screen.getByRole("combobox")).toHaveValue("2000-01-01");
  expect(onChange).not.toHaveBeenCalled();
});
