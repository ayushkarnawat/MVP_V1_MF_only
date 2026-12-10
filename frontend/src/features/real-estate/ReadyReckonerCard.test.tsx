import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatCompactRupees, formatPercent, formatRupees } from "../../lib/format";
import { realEstateCopy as copy } from "./realEstateCopy";
import valuation from "./fixtures/re_property_valuation.json";
import delhi from "./fixtures/re_rr_delhi.json";
import reminders from "./fixtures/re_reminders.json";
import { ReadyReckonerCard } from "./ReadyReckonerCard";
import { PropertyReminderCard } from "./PropertyReminderCard";
import { RemindersSettingsBlock } from "./RemindersSettingsBlock";

afterEach(cleanup);

it('Ready Reckoner typed-rate card and Delhi category picker, result text "Reference rate for stamp duty, not market value" (R10, W10)', () => {
  const onCalculate = vi.fn();
  const onUse = vi.fn();
  const inputs = { rate: "80000", unit: "sqm" as const, area_basis: "built_up" as const, year: 2026, zone_label: "Zone 4", area: "133.8" };
  const view = render(<ReadyReckonerCard mode="typed" initialInputs={inputs} result={valuation.ready_reckoner} currentValue={valuation.property.current_value} onCalculate={onCalculate} onUse={onUse} />);
  expect(screen.getByText(copy.referenceOnly)).toBeInTheDocument();
  expect(screen.getByText(copy.referenceExplanation)).toBeInTheDocument();
  expect(screen.getByLabelText("Rate", { exact: true })).toHaveValue(inputs.rate);
  expect(screen.getByLabelText("Area basis", { exact: true })).toHaveValue(inputs.area_basis);
  expect(screen.getByText("Illustrative rate, not an actual RR figure")).toBeInTheDocument();
  expect(screen.getByTestId("re-rr-value")).toHaveTextContent(formatRupees(valuation.ready_reckoner.value));
  expect(screen.getByTestId("re-rr-difference")).toHaveTextContent(formatPercent(valuation.ready_reckoner.difference_percent, { digits: 2 }));
  expect(onUse).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Use RR as current value" }));
  expect(onUse).toHaveBeenCalledWith({ value: valuation.ready_reckoner.value, source: "ready_reckoner" });
  fireEvent.change(screen.getByLabelText("Rate", { exact: true }), { target: { value: "81000" } });
  expect(onCalculate).toHaveBeenLastCalledWith({ ...inputs, rate: "81000" });
  expect(screen.getByText("Where do I find my state's rate?")).toBeInTheDocument();
  for (const name of ["Maharashtra · IGR Ready Reckoner", "Delhi · e-Circle rate"]) {
    const link = screen.getByRole("link", { name });
    expect(link).toHaveAttribute("href", name.startsWith("Maharashtra") ? "https://igrmaharashtra.gov.in/Home/asr_about" : delhi.source_url);
    expect(link).toHaveAttribute("target", "_blank");
  }
  view.unmount();
  const onCategoryChange = vi.fn();
  render(<ReadyReckonerCard mode="delhi" pin="110017" category="D" categories={delhi.categories} result={delhi} currentValue="22500000" onCategoryChange={onCategoryChange} onUse={onUse} />);
  expect(screen.getByLabelText("PIN", { exact: true })).toHaveValue("110017");
  const category = screen.getByRole("combobox", { name: /Colony category/ });
  expect(category).toHaveValue("D");
  expect(within(category).getAllByRole("option").map(option => option.getAttribute("value"))).toEqual(delhi.categories);
  expect(screen.getByText(copy.referenceExplanation)).toBeInTheDocument();
  expect(screen.getByTestId("re-rr-rate")).toHaveTextContent(formatRupees(delhi.rate));
  expect(screen.getByTestId("re-rr-value")).toHaveTextContent(formatRupees(delhi.reference_value));
  expect(screen.getByText("illustrative", { exact: true })).toBeInTheDocument();
  fireEvent.change(category, { target: { value: "E" } });
  expect(onCategoryChange).toHaveBeenCalledWith("E");
  expect(onUse).toHaveBeenCalledOnce();
});

it("combined reminder message and family limit (W7)", () => {
  const onUpdateValue = vi.fn();
  const onKeep = vi.fn();
  const onSnooze = vi.fn();
  const card = render(<PropertyReminderCard data={reminders} onUpdateValue={onUpdateValue} onKeep={onKeep} onSnooze={onSnooze} />);
  expect(screen.getAllByTestId("re-reminder-message")).toHaveLength(1);
  expect(screen.getByTestId("re-reminder-message")).toHaveTextContent(reminders.message);
  expect(screen.getByTestId("re-reminder-value")).toHaveTextContent(formatCompactRupees(reminders.value_used));
  expect(screen.getByTestId("re-reminder-typed-value")).toHaveTextContent(formatCompactRupees(reminders.typed_value));
  expect(screen.getByTestId("re-reminder-net-value")).toHaveTextContent(formatCompactRupees(reminders.net_value));
  for (const [name, callback] of [["Update value", onUpdateValue], ["Keep this value", onKeep], ["Snooze for 3 months", onSnooze]] as const) {
    fireEvent.click(screen.getByRole("button", { name, exact: true }));
    expect(callback).toHaveBeenCalledOnce();
  }
  expect(onSnooze).toHaveBeenCalledWith(3);
  card.unmount();
  render(<RemindersSettingsBlock data={reminders} />);
  expect(screen.getByText("for the whole family")).toBeInTheDocument();
  for (const value of [reminders.family_limit, reminders.property_value, reminders.loan_balance, reminders.sgb_maturity, reminders.privacy_note]) {
    expect(screen.getByText(value, { exact: true })).toBeInTheDocument();
  }
  expect(screen.getByText("SGB early-redemption window")).toBeInTheDocument();
  expect(screen.getByText("Off", { exact: true })).toBeInTheDocument();
});
