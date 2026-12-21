import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { formatCompactRupees, formatPercent, formatRupees } from "../../lib/format";
import loan from "./fixtures/re_loan.json";
import rent from "./fixtures/re_rent.json";
import rentCheck from "./fixtures/re_rent_check.json";
import valuation from "./fixtures/re_property_valuation.json";
import { LoanPanel } from "./LoanPanel";
import { LoanSolveSheet } from "./LoanSolveSheet";
import { BorrowerShareChips } from "./BorrowerShareChips";
import { OwnershipRelationRow } from "./OwnershipRelationRow";
import { OwnershipSplitEditor } from "./OwnershipSplitEditor";
import { RentExpensesPanel } from "./RentExpensesPanel";
import { RentCheckCard } from "./RentCheckCard";

afterEach(cleanup);

const owners = [
  { member_id: "00000000-0000-0000-0000-000000000001", name: "Mr X", share_pct: "50", relation: null },
  { member_id: "00000000-0000-0000-0000-000000000002", name: "Mrs X", share_pct: "25", relation: null },
  { member_id: null, name: null, share_pct: "25", relation: "Sibling" },
];

it("loan panel solves any three of four (V9, R8)", async () => {
  const onAddLoan = vi.fn();
  const onUseEstimate = vi.fn();
  const panel = render(<LoanPanel loans={[loan]} propertyValue={valuation.property.current_value} netValue={valuation.property.net_value} onAddLoan={onAddLoan} onUseEstimate={onUseEstimate} />);
  expect(screen.getByText(loan.source_label)).toBeInTheDocument();
  expect(screen.getByTestId("re-loan-outstanding")).toHaveTextContent(formatRupees(loan.outstanding));
  expect(screen.getByTestId("re-loan-net-value")).toHaveTextContent(formatCompactRupees(valuation.property.net_value));
  expect(screen.getByTestId("re-loan-ltv")).toHaveTextContent(formatPercent(loan.ltv));
  fireEvent.click(screen.getByRole("button", { name: /Add another loan/ }));
  expect(onAddLoan).toHaveBeenCalledOnce();
  fireEvent.click(screen.getByRole("button", { name: /^Use estimated/ }));
  expect(onUseEstimate).toHaveBeenCalledWith(loan);
  panel.unmount();
  const solution = { amount: loan.amount, emi: loan.emi, rate: loan.rate, months: loan.months };
  const fields = [
    { key: "amount", label: "Loan amount", blank: "", solved: loan.amount },
    { key: "emi", label: "EMI", blank: "", solved: loan.emi },
    { key: "rate", label: "Rate", blank: "", solved: loan.rate },
    { key: "months", label: "Tenure", blank: null, solved: loan.months },
  ] as const;
  for (const field of fields) {
    const initialValue = { ...solution, [field.key]: field.blank };
    const { [field.key]: omitted, ...known } = initialValue;
    void omitted;
    const onSolve = vi.fn().mockResolvedValue(solution);
    const onSave = vi.fn();
    const view = render(<LoanSolveSheet open initialValue={initialValue} loan={loan} onSolve={onSolve} onSave={onSave} onCancel={vi.fn()} />);
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await waitFor(() => expect(onSolve).toHaveBeenCalledWith(known));
    await waitFor(() => expect(screen.getByLabelText(field.label, { exact: true })).toHaveValue(field.solved));
    expect(screen.getByText("Solved from the other three")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Save loan" }));
    expect(onSave).toHaveBeenCalledWith(solution);
    view.unmount();
  }
});

it("borrower share chips (W6)", () => {
  const onChange = vi.fn();
  const view = render(<BorrowerShareChips owners={owners} value={null} onChange={onChange} />);
  expect(screen.getByRole("button", { name: "Same as ownership" })).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(screen.getByRole("button", { name: "Only Mr X" }));
  const onlyMrX = [{ member_id: owners[0].member_id, share_pct: "100" }];
  expect(onChange).toHaveBeenCalledWith(onlyMrX);
  view.rerender(<BorrowerShareChips owners={owners} value={onlyMrX} onChange={onChange} />);
  expect(screen.getByRole("button", { name: "Only Mr X" })).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(screen.getByRole("button", { name: "Choose shares" }));
  expect(screen.getByTestId("re-borrower-shares")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Same as ownership" }));
  expect(onChange).toHaveBeenLastCalledWith(null);
});

it("borrower share chips are inert when read-only", () => {
  const onChange = vi.fn();
  render(<BorrowerShareChips owners={owners} value={null} onChange={onChange} readOnly />);
  const only = screen.getByRole("button", { name: "Only Mr X" });
  expect(only).toBeDisabled();
  fireEvent.click(only);
  expect(onChange).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: "Same as ownership" })).toHaveAttribute("aria-pressed", "true");
});

it("outside co-owner entered as relation, no name field (R11, W6)", () => {
  const onChange = vi.fn();
  const row = render(<OwnershipRelationRow value={owners[2]} onChange={onChange} />);
  const relation = screen.getByRole("combobox", { name: "Relation" });
  expect(within(relation).getAllByRole("option").map(option => option.textContent)).toEqual(["Spouse", "Parent", "Child", "Sibling", "Relative", "Business partner", "Other"]);
  expect(screen.queryByLabelText(/name/i)).not.toBeInTheDocument();
  fireEvent.change(relation, { target: { value: "Parent" } });
  expect(onChange).toHaveBeenCalledWith({ ...owners[2], relation: "Parent" });
  row.unmount();
  const onSave = vi.fn();
  const editor = render(<OwnershipSplitEditor owners={owners} familyNetValue="6750000" onChange={onChange} onSave={onSave} />);
  expect(screen.getByText("Total 100%")).toBeInTheDocument();
  expect(screen.getByText("We never ask for the co-owner’s name. Their share is not counted in your family totals.")).toBeInTheDocument();
  expect(screen.getByTestId("re-ownership-family-net")).toHaveTextContent(formatCompactRupees("6750000"));
  expect(screen.queryByLabelText(/name/i)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(onSave).toHaveBeenCalledWith(owners);
  editor.rerender(<OwnershipSplitEditor owners={owners.map((owner, index) => index === 2 ? { ...owner, share_pct: "20" } : owner)} familyNetValue="6750000" onChange={onChange} onSave={onSave} />);
  expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  expect(screen.getByTestId("re-ownership-total")).toHaveTextContent("95%");
  expect(screen.getByRole("button", { name: "Save" })).toHaveAccessibleDescription(/100%/);
});

it("rent panel and rent check (R9, V10)", () => {
  const onEditRent = vi.fn();
  const panel = render(<RentExpensesPanel data={rent} occupancy="rented" onEditRent={onEditRent} />);
  expect(screen.getByTestId("re-rent-monthly")).toHaveTextContent(formatRupees(rent.items[0].amount));
  expect(screen.getByTestId("re-rent-annual")).toHaveTextContent(formatCompactRupees(rent.annual_rent));
  expect(screen.getByTestId("re-rent-net-income")).toHaveTextContent(formatRupees(rent.annual_net_rent));
  for (const [id, value] of [["gross-yield", rent.gross_yield], ["yield-on-cost", rent.yield_on_cost], ["net-yield", rent.net_yield]]) {
    expect(screen.getByTestId("re-rent-" + id)).toHaveTextContent(formatPercent(value));
  }
  expect(screen.getByText("Not subtracting EMI: its principal part reduces the loan and already raises net value.")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Edit rent" }));
  expect(onEditRent).toHaveBeenCalledOnce();
  panel.rerender(<RentExpensesPanel data={rentCheck} occupancy="rented" onEditRent={onEditRent} />);
  expect(screen.getByTestId("re-rent-monthly")).toHaveTextContent(formatRupees(rentCheck.items[1].amount));
  expect(within(screen.getByTestId("re-rent-history")).getByText(formatRupees(rentCheck.items[0].amount), { exact: false })).toBeInTheDocument();
  panel.rerender(<RentExpensesPanel data={rent} occupancy="vacant" onEditRent={onEditRent} />);
  expect(screen.queryByTestId("re-rent-net-yield")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Not rented · add rent" })).toBeInTheDocument();
  panel.unmount();
  const onKeep = vi.fn();
  const onChanged = vi.fn();
  const onVacant = vi.fn();
  render(<RentCheckCard propertyName="Flat · Baner" data={rent} onKeep={onKeep} onChanged={onChanged} onVacant={onVacant} />);
  expect(screen.getByText("Is the rent still " + formatRupees(rent.items[0].amount) + " a month?")).toBeInTheDocument();
  for (const [name, callback] of [["Yes", onKeep], ["It changed", onChanged], ["Vacant now", onVacant]] as const) {
    fireEvent.click(screen.getByRole("button", { name }));
    expect(callback).toHaveBeenCalledOnce();
  }
});
