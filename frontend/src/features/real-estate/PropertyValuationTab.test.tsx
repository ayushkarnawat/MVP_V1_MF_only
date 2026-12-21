import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatCompactRupees, formatRupees } from "../../lib/format";
import { realEstateCopy as copy } from "./realEstateCopy";
import valuation from "./fixtures/re_property_valuation.json";
import updateValue from "./fixtures/re_update_value_sheet.json";
import indexCheck from "./fixtures/re_index_check.json";
import indexRevised from "./fixtures/re_index_revised.json";
import { PropertyValuationTab } from "./PropertyValuationTab";
import { UpdateValueSheet } from "./UpdateValueSheet";
import { IndexEstimateBlock } from "./IndexEstimateBlock";

const ddmmyyyy = (iso: string) => iso.split("-").reverse().join("/");
import { IndexCheckCard } from "./IndexCheckCard";

afterEach(cleanup);

it("valuation tab shows value, source badge, index estimate and net value (R6)", () => {
  const onUpdateValue = vi.fn();
  render(<PropertyValuationTab data={valuation} estimate={indexCheck.estimate} onUpdateValue={onUpdateValue} />);
  expect(screen.getByTestId("re-valuation-current-value")).toHaveTextContent(formatCompactRupees(valuation.property.current_value));
  expect(within(screen.getByTestId("re-valuation-current-value")).getByTestId("gx-source-badge")).toHaveTextContent(copy.selfEstimated);
  expect(screen.getByTestId("re-valuation-net-value")).toHaveTextContent(formatCompactRupees(valuation.property.net_value));
  expect(screen.getByTestId("re-valuation-index-estimate")).toHaveTextContent(formatCompactRupees(indexCheck.estimate.value));
  expect(screen.getByTestId("re-valuation-index-estimate")).toHaveTextContent(indexCheck.estimate.source_label);
  const history = within(screen.getByRole("table", { name: "Valuation history" }));
  for (const row of valuation.valuations) expect(history.getByText(formatRupees(row.value))).toBeInTheDocument();
  expect(screen.getByText(copy.disclaimer)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Update value" }));
  expect(onUpdateValue).toHaveBeenCalledOnce();
});

it("update sheet Save disabled until a source chip is chosen (R7)", () => {
  const onSave = vi.fn();
  const onCancel = vi.fn();
  render(<UpdateValueSheet open initialValue={{ ...updateValue, source: null }} estimate={indexCheck.estimate} onSave={onSave} onCancel={onCancel} />);
  expect(screen.getByRole("dialog", { name: "Update value" })).toBeInTheDocument();
  expect(screen.getByLabelText(/Current estimated value/)).toHaveValue(updateValue.value);
  expect(screen.getByLabelText(/Valuation date/)).toHaveValue(ddmmyyyy(updateValue.as_of));
  expect(screen.getByLabelText("Note")).toBeInTheDocument();
  const save = screen.getByRole("button", { name: "Save value" });
  expect(save).toBeDisabled();
  fireEvent.click(save);
  expect(onSave).not.toHaveBeenCalled();
  for (const name of ["Self-estimated", "Broker estimate", "Valuation report", "Ready Reckoner", "Index estimate", "Other"]) {
    const chip = screen.getByRole("button", { name });
    expect(chip).toHaveAttribute("aria-pressed", "false");
  }
  fireEvent.click(screen.getByRole("button", { name: "Self-estimated" }));
  expect(save).toBeEnabled();
  fireEvent.click(save);
  expect(onSave).toHaveBeenCalledWith(updateValue);
  fireEvent.click(screen.getByRole("button", { name: "Index estimate" }));
  fireEvent.click(screen.getByRole("button", { name: "Use" }));
  expect(screen.getByLabelText(/Current estimated value/)).toHaveValue(indexCheck.estimate.value);
  fireEvent.click(save);
  expect(onSave).toHaveBeenLastCalledWith(expect.objectContaining({ value: indexCheck.estimate.value, source: "index_estimate_accepted" }));
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(onCancel).toHaveBeenCalledOnce();
});

it('index label shows quarter and "Lower confidence" chip (W9)', () => {
  const view = render(<IndexEstimateBlock estimate={indexCheck.estimate} previousEstimate={null} fixed={false} onFixedChange={vi.fn()} />);
  expect(screen.getByText(indexCheck.estimate.source_label)).toBeInTheDocument();
  expect(screen.queryByText("Lower confidence")).not.toBeInTheDocument();
  expect(screen.queryByText(copy.todoCopy.indexRevised)).not.toBeInTheDocument();
  view.rerender(<IndexEstimateBlock estimate={{ ...indexRevised.estimate, lower_confidence: true }} previousEstimate={indexCheck.estimate} fixed={false} onFixedChange={vi.fn()} />);
  expect(screen.getByText(indexRevised.estimate.source_label)).toBeInTheDocument();
  expect(screen.getByText("Lower confidence")).toHaveAttribute("data-testid", "gx-status-chip");
  expect(screen.getByText(copy.todoCopy.indexRevised)).toBeInTheDocument();
  expect(screen.getByTestId("re-index-revision")).toHaveTextContent(formatCompactRupees(indexCheck.estimate.value));
  expect(screen.getByTestId("re-index-revision")).toHaveTextContent(formatCompactRupees(indexRevised.estimate.value));
});

it('"Keep my value fixed" toggle (W9)', () => {
  const onFixedChange = vi.fn();
  const view = render(<IndexEstimateBlock estimate={indexCheck.estimate} previousEstimate={null} fixed={false} onFixedChange={onFixedChange} />);
  expect(screen.getByRole("switch", { name: copy.todoCopy.keepFixed })).not.toBeChecked();
  fireEvent.click(screen.getByRole("switch", { name: copy.todoCopy.keepFixed }));
  expect(onFixedChange).toHaveBeenLastCalledWith(true);
  view.rerender(<IndexEstimateBlock estimate={indexCheck.estimate} previousEstimate={null} fixed onFixedChange={onFixedChange} />);
  expect(screen.getByRole("switch", { name: copy.todoCopy.keepFixed })).toBeChecked();
  expect(screen.getByText(copy.todoCopy.fixedExplanation)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("switch", { name: copy.todoCopy.keepFixed }));
  expect(onFixedChange).toHaveBeenLastCalledWith(false);
});

it('one-tap check buttons Keep, Use, Enter, "I know the rate per sq ft" (V8)', () => {
  const onKeep = vi.fn();
  const onUse = vi.fn();
  const onEnter = vi.fn();
  const onRatePerSqFt = vi.fn();
  render(<IndexCheckCard property={valuation.property} estimate={indexCheck.estimate} onKeep={onKeep} onUse={onUse} onEnter={onEnter} onRatePerSqFt={onRatePerSqFt} />);
  expect(onKeep).not.toHaveBeenCalled();
  expect(onUse).not.toHaveBeenCalled();
  expect(screen.getByText(indexCheck.estimate.source_label)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Keep " + formatCompactRupees(valuation.property.current_value) }));
  expect(onKeep).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button", { name: "Use " + formatCompactRupees(indexCheck.estimate.value) }));
  expect(onUse).toHaveBeenCalledWith({ value: indexCheck.estimate.value, as_of: indexCheck.estimate.as_of, source: "index_estimate_accepted" });
  fireEvent.click(screen.getByRole("button", { name: "Enter a new value" }));
  expect(onEnter).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button", { name: "I know the rate per sq ft" }));
  expect(onRatePerSqFt).toHaveBeenCalledOnce();
});

it("valuation tab renders appreciation and last valuation report tiles (R6)", () => {
  render(<PropertyValuationTab data={valuation} estimate={indexCheck.estimate} onUpdateValue={vi.fn()} />);
  expect(screen.getByText("Appreciation")).toBeInTheDocument();
  expect(screen.getByText("62.7%")).toBeInTheDocument();
  expect(screen.getByText("Last valuation report")).toBeInTheDocument();
  expect(screen.getByText("₹1.22 Cr")).toBeInTheDocument();
});

it("update sheet shows formatted date display and illustrative chip (R7)", () => {
  render(<UpdateValueSheet open initialValue={updateValue} estimate={indexCheck.estimate} onSave={vi.fn()} onCancel={vi.fn()} />);
  expect(screen.getByDisplayValue("30/09/2026")).toBeInTheDocument();
  expect(screen.getByText("illustrative")).toBeInTheDocument();
});

it("index estimate block renders disclaimer (W9)", () => {
  render(<IndexEstimateBlock estimate={indexCheck.estimate} previousEstimate={null} fixed={false} onFixedChange={vi.fn()} />);
  expect(screen.getByText(indexCheck.estimate.disclaimer)).toBeInTheDocument();
});
