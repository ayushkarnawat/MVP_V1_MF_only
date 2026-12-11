import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AddPropertyFlow } from "./AddPropertyFlow";
import type { AddPropertyFlowProps, PropertyFormState } from "./AddPropertyFlow.props";

afterEach(cleanup);

const defaults: AddPropertyFlowProps = {
  asOf: "2026-12-11",
  member: { id: "member-1", name: "Test Owner" },
  pinLookup: null,
  estimatePreview: null,
  stampDutyEstimate: null,
  onSave: vi.fn(),
  onCancel: vi.fn(),
  onUseExisting: vi.fn(),
};

it("reports full form changes across steps and saves the selected fields", () => {
  const onChange = vi.fn();
  const onSave = vi.fn();
  const initialValues: PropertyFormState = { purchase_price: "7500000", loan_rate: "8.50" };
  render(<AddPropertyFlow {...defaults} initialValues={initialValues} onChange={onChange} onSave={onSave} />);
  expect(onChange).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Flat" }));
  expect(onChange).toHaveBeenLastCalledWith({ ...initialValues, type: "flat" });
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  fireEvent.change(screen.getByLabelText("TODO(copy): Buyer kind"), { target: { value: "joint" } });
  fireEvent.change(screen.getByLabelText("TODO(copy): Area kind"), { target: { value: "rural" } });
  const expected = { ...initialValues, type: "flat", buyer_kind: "joint", area_kind: "rural" };
  expect(onChange).toHaveBeenLastCalledWith(expected);
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  fireEvent.change(screen.getByLabelText("Tenure"), { target: { value: "20" } });
  expect(onChange).toHaveBeenLastCalledWith({ ...expected, loan_tenure_years: "20" });
  expect(screen.getByLabelText("Tenure")).toHaveValue("20");
  fireEvent.click(screen.getByRole("button", { name: "Back" }));
  expect(screen.getByLabelText("TODO(copy): Buyer kind")).toHaveValue("joint");
  expect(screen.getByLabelText("TODO(copy): Area kind")).toHaveValue("rural");
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  fireEvent.click(screen.getByRole("button", { name: "Save property" }));
  expect(onSave).toHaveBeenCalledWith({ ...expected, loan_tenure_years: "20" });
  expect(initialValues).toEqual({ purchase_price: "7500000", loan_rate: "8.50" });
});

it("keeps new fields optional and supports editing without an onChange prop", () => {
  const onSave = vi.fn();
  render(<AddPropertyFlow {...defaults} initialStep={2} onSave={onSave} />);
  for (const label of ["TODO(copy): Buyer kind", "TODO(copy): Area kind"]) {
    expect(screen.getByLabelText(label)).toHaveValue("");
    expect(screen.getByLabelText(label)).not.toBeRequired();
  }
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  expect(screen.getByLabelText("Tenure")).toHaveValue("");
  expect(screen.getByLabelText("Tenure")).not.toBeRequired();
  fireEvent.change(screen.getByLabelText("Tenure"), { target: { value: "15" } });
  fireEvent.change(screen.getByLabelText("Tenure"), { target: { value: "" } });
  fireEvent.click(screen.getByRole("button", { name: "Skip for now" }));
  expect(onSave).toHaveBeenCalledWith({ loan_tenure_years: "" });
});

it("retains initial buyer kind, area kind and loan tenure", () => {
  const onSave = vi.fn();
  const initialValues: PropertyFormState = { buyer_kind: "female", area_kind: "metro_cess", loan_tenure_years: "25" };
  render(<AddPropertyFlow {...defaults} initialStep={2} initialValues={initialValues} onSave={onSave} />);
  expect(screen.getByLabelText("TODO(copy): Buyer kind")).toHaveValue("female");
  expect(screen.getByLabelText("TODO(copy): Area kind")).toHaveValue("metro_cess");
  fireEvent.click(screen.getByRole("button", { name: "Continue" }));
  expect(screen.getByLabelText("Tenure")).toHaveValue("25");
  fireEvent.click(screen.getByRole("button", { name: "Skip for now" }));
  expect(onSave).toHaveBeenCalledWith(initialValues);
});
