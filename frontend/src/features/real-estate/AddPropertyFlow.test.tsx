import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatArea, formatCompactRupees, formatRupees } from "../../lib/format";
import { realEstateCopy as copy } from "./realEstateCopy";
import family from "./fixtures/re_dashboard_family.json";
import valuation from "./fixtures/re_property_valuation.json";
import pinLookup from "./fixtures/re_pin_lookup.json";
import estimatePreview from "./fixtures/re_estimate_preview.json";
import { AddPropertyFlow } from "./AddPropertyFlow";
import { PropertyBasicsStep } from "./PropertyBasicsStep";
import { CostValueStep } from "./CostValueStep";
import { IncomeLoanStep } from "./IncomeLoanStep";
import { DuplicatePropertyBanner } from "./DuplicatePropertyBanner";
import { WorthAboutTodayField } from "./WorthAboutTodayField";

afterEach(cleanup);

const member = { id: "00000000-0000-0000-0000-000000000001", name: "Mr X" };
const basics = { type: "flat" as const, pin: "411045", purchase_price: "7500000", purchase_month: "2021-06", locality: "Baner" };
// Form state, not a new API request shape. The parent supplies computed amounts.
const costValue = {
  ...basics, purchase_date: "2021-06-15", stamp_duty: "500000",
  capital_items: [{ kind: "renovation" as const, amount: "300000", flow_date: "2021-10-01" }],
  area: "1200", area_unit: "sq_ft" as const,
  valuation: { value: valuation.property.current_value, as_of: valuation.property.as_of, source: "self" as const },
};
const defaults = {
  asOf: family.as_of, member, pinLookup, estimatePreview,
  stampDutyEstimate: "555000", onSave: vi.fn(), onCancel: vi.fn(), onUseExisting: vi.fn(),
};

it("four typed fields add flow (V7)", () => {
  const step = render(<PropertyBasicsStep value={basics} pinLookup={pinLookup} onChange={vi.fn()} />);
  for (const name of ["Flat", "House", "Plot or land", "Office or shop"]) expect(screen.getByRole("button", { name })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Flat" })).toHaveAttribute("aria-pressed", "true");
  for (const office of pinLookup.offices) expect(screen.getByRole("button", { name: office.office_name })).toBeInTheDocument();
  expect(screen.getByText("Pune · Maharashtra (from the PIN)")).toBeInTheDocument();
  step.unmount();
  const onSave = vi.fn();
  render(<AddPropertyFlow {...defaults} initialStep={1} initialValues={{}} onSave={onSave} />);
  expect(screen.getByRole("button", { name: "Save property" })).toBeDisabled();
  for (const label of copy.steps) expect(screen.getByText(label)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Flat" }));
  fireEvent.change(screen.getByLabelText(/PIN code/), { target: { value: basics.pin } });
  fireEvent.click(screen.getByRole("button", { name: "Baner" }));
  fireEvent.change(screen.getByLabelText(/Purchase price/), { target: { value: basics.purchase_price } });
  fireEvent.change(screen.getByLabelText(/Bought in/), { target: { value: basics.purchase_month } });
  expect(screen.getByText("Day optional")).toBeInTheDocument();
  expect(screen.getByLabelText("Name")).toHaveValue("Flat · Baner");
  expect(screen.getByTestId("re-add-owner")).toHaveTextContent("Mr X · 100%");
  expect(screen.getByTestId("re-add-stamp-duty")).toHaveTextContent(formatRupees(defaults.stampDutyEstimate));
  expect(screen.getByTestId("re-add-stamp-duty")).toHaveTextContent(/estimated/i);
  expect(screen.getByTestId("re-add-estimate")).toHaveTextContent(formatCompactRupees(estimatePreview.estimate.value));
  expect(screen.getByTestId("re-add-estimate")).toHaveTextContent(estimatePreview.estimate.source_label);
  expect(screen.getByText(/Rent, loan and size are optional/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Save property" }));
  expect(onSave).toHaveBeenCalledOnce();
  expect(onSave.mock.calls[0][0]).toEqual(expect.objectContaining({ type: "flat", pin: basics.pin, purchase_price: basics.purchase_price, purchase_month: basics.purchase_month }));
});

it("step 2 shows cost items, area unit hint, today's value block (R4)", () => {
  const onChange = vi.fn();
  render(<CostValueStep value={costValue} investedCost={valuation.property.invested} estimatePreview={estimatePreview} stampDutyEstimate={defaults.stampDutyEstimate} onChange={onChange} />);
  for (const label of ["Purchase price", "Purchase date", "Stamp duty + registration", "Renovation", "Carpet area", "Current estimated value", "Valuation date", "Source"]) {
    expect(screen.getByLabelText(new RegExp(label.replace(/[+]/g, "\\+")))).toBeInTheDocument();
  }
  expect(screen.getByText("Other capital items: brokerage, extensions")).toBeInTheDocument();
  expect(screen.getByText("Recurring costs go in step 3")).toBeInTheDocument();
  expect(screen.getByTestId("re-add-invested-cost")).toHaveTextContent(formatRupees(valuation.property.invested));
  expect(screen.getByTestId("re-add-area-preview")).toHaveTextContent(formatArea(costValue.area, costValue.area_unit));
  expect(screen.getByText("Show unit: sq ft · sq m · sq yd · acre · guntha")).toBeInTheDocument();
  expect(screen.queryByLabelText(/Plot area/)).not.toBeInTheDocument();
  expect(screen.getByText(copy.todayValue)).toBeInTheDocument();
  expect(screen.getByLabelText(/Stamp duty \+ registration/)).not.toHaveAttribute("readonly");
  expect(screen.getByTestId("re-add-current-value")).toHaveTextContent(formatRupees(costValue.valuation.value));
  expect(screen.getByTestId("re-add-estimate")).toHaveTextContent(estimatePreview.estimate.source_label);
  expect(onChange).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Use suggestion" }));
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({
    valuation: { value: estimatePreview.estimate.value, as_of: estimatePreview.estimate.as_of, source: "index_estimate_accepted" },
  }));
});

it("step 3 skippable (R5)", () => {
  const onSkip = vi.fn();
  const step = render(<IncomeLoanStep value={{}} onChange={vi.fn()} onSkip={onSkip} onSave={vi.fn()} onBack={vi.fn()} />);
  for (const text of ["Rent", "Yearly costs", "Loan"]) expect(screen.getByText(text)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Skip for now" })).toBeEnabled();
  fireEvent.click(screen.getByRole("button", { name: "Skip for now" }));
  expect(onSkip).toHaveBeenCalledOnce();
  step.unmount();
  const onSave = vi.fn();
  render(<AddPropertyFlow {...defaults} initialStep={3} initialValues={basics} onSave={onSave} />);
  fireEvent.click(screen.getByRole("button", { name: "Skip for now" }));
  expect(onSave).toHaveBeenCalledOnce();
  expect(onSave.mock.calls[0][0]).toEqual(expect.objectContaining(basics));
});

it('"Worth about today?" appears for an old purchase (W5)', () => {
  const onChange = vi.fn();
  const field = render(<WorthAboutTodayField value="" onChange={onChange} />);
  expect(screen.getByLabelText(copy.todoCopy.worthToday)).not.toBeRequired();
  fireEvent.change(screen.getByLabelText(copy.todoCopy.worthToday), { target: { value: "11000000" } });
  expect(onChange).toHaveBeenCalledWith("11000000");
  field.unmount();
  const view = render(<AddPropertyFlow {...defaults} initialStep={2} initialValues={{ ...basics, purchase_price: "3200000", purchase_month: "2009-03" }} estimatePreview={{ estimate: null }} />);
  expect(screen.getByLabelText(copy.todoCopy.worthToday)).not.toBeRequired();
  expect(screen.getByText("No index estimate for a purchase this old. Appreciation is hidden for purchase-price-only values older than 5 years.")).toBeInTheDocument();
  expect(screen.getByTestId("re-add-appreciation").textContent).toBe("–");
  expect(screen.queryByRole("button", { name: "Use suggestion" })).not.toBeInTheDocument();
  view.unmount();
  render(<AddPropertyFlow {...defaults} initialStep={2} initialValues={{ ...basics, purchase_month: "2026-06" }} estimatePreview={{ estimate: null }} />);
  expect(screen.getByLabelText(copy.todoCopy.worthToday)).not.toBeRequired();
});

it('duplicate warning "Is this the same flat?" (W5)', () => {
  const properties = [{ ...family.properties[3], pin: basics.pin, type: basics.type }];
  const onSame = vi.fn();
  const onAddAnother = vi.fn();
  const banner = render(<DuplicatePropertyBanner properties={properties} onSame={onSame} onAddAnother={onAddAnother} />);
  expect(screen.getByText(copy.todoCopy.duplicate)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Yes, it is the same" }));
  expect(onSame).toHaveBeenCalledWith(properties[0].id);
  fireEvent.click(screen.getByRole("button", { name: "No, add another" }));
  expect(onAddAnother).toHaveBeenCalledOnce();
  banner.unmount();
  const onSave = vi.fn();
  const onUseExisting = vi.fn();
  render(<AddPropertyFlow {...defaults} initialStep={2} initialValues={basics} possibleDuplicates={properties} onSave={onSave} onUseExisting={onUseExisting} />);
  expect(screen.getByText(copy.todoCopy.duplicate)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Yes, it is the same" }));
  expect(onUseExisting).toHaveBeenCalledWith(properties[0].id);
  expect(onSave).not.toHaveBeenCalled();
});

it("stamp duty field empty with hint for an unseeded state (W5)", () => {
  const onChange = vi.fn();
  render(<CostValueStep value={{ ...costValue, stamp_duty: "" }} investedCost={valuation.property.invested} estimatePreview={{ estimate: null }} stampDutyEstimate={null} stateName="Karnataka" onChange={onChange} />);
  const field = screen.getByLabelText(/Stamp duty \+ registration/);
  expect(field).toHaveValue("");
  expect(screen.getByText("Not available for Karnataka yet. Add the amount if you know it.")).toBeInTheDocument();
  expect(field).not.toBeRequired();
  fireEvent.change(field, { target: { value: "180000" } });
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ stamp_duty: "180000" }));
});

it("computes value per sq ft and removes TODO(copy) from buyer/area options (R4)", () => {
  render(<CostValueStep value={costValue} investedCost={valuation.property.invested} estimatePreview={estimatePreview} stampDutyEstimate={defaults.stampDutyEstimate} onChange={vi.fn()} />);
  expect(screen.getByText(/₹11,250 on 1,200 sq ft/)).toBeInTheDocument();
  expect(screen.getByRole("option", { name: "Male" })).toBeInTheDocument();
  expect(screen.getByRole("option", { name: "Urban" })).toBeInTheDocument();
  expect(screen.queryByText(/TODO\(copy\): Male/)).not.toBeInTheDocument();
});

it("rewords duplicate banner without using property name as owner (W5)", () => {
  const properties = [{ ...family.properties[3], name: "Baner Flat", pin: "411045", type: "flat" }];
  render(<DuplicatePropertyBanner properties={properties} onSame={vi.fn()} onAddAnother={vi.fn()} />);
  expect(screen.queryByText(/Baner Flat already has/)).not.toBeInTheDocument();
  expect(screen.getByText(/A flat you added, Baner Flat,/)).toBeInTheDocument();
});

it("rented_since_opens_calendar_and_blocks_typing", () => {
  const onChange = vi.fn();
  render(
    <IncomeLoanStep
      value={{ ...costValue, rented_since: "2026-12-01" }}
      onChange={onChange}
      onSkip={vi.fn()}
      onSave={vi.fn()}
      onBack={vi.fn()}
    />,
  );
  const input = screen.getByLabelText("Rented since");
  fireEvent.change(input, { target: { value: "2020-01-01" } });
  expect(onChange).not.toHaveBeenCalled();

  fireEvent.click(input);
  const calendar = screen.getByTestId("qf-date-calendar");
  fireEvent.click(within(calendar).getByRole("button", { name: /^15 / }));
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ rented_since: "2026-12-15" }));
});

it("loan_start_date_opens_calendar_and_blocks_typing", () => {
  const onChange = vi.fn();
  render(
    <IncomeLoanStep
      value={{ ...costValue, loan_start_date: "2026-12-01" }}
      onChange={onChange}
      onSkip={vi.fn()}
      onSave={vi.fn()}
      onBack={vi.fn()}
    />,
  );
  const input = screen.getByLabelText("Start date *");
  fireEvent.change(input, { target: { value: "2020-01-01" } });
  expect(onChange).not.toHaveBeenCalled();

  fireEvent.click(input);
  const calendar = screen.getByTestId("qf-date-calendar");
  fireEvent.click(within(calendar).getByRole("button", { name: /^15 / }));
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ loan_start_date: "2026-12-15" }));
});
