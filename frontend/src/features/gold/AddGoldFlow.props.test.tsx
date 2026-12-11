import { StrictMode } from "react";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AddGoldFlow } from "./AddGoldFlow";
import type { AddGoldValues } from "./goldAdd.types";
import sgb from "./fixtures/gold_holding_sgb.json";
import { goldCopy } from "./goldCopy";

afterEach(cleanup);

const members = sgb.holding.owners.map(owner => ({ id: owner.member_id, name: owner.name }));
const values: AddGoldValues = {
  gold_type: "sgb", member_id: members[0].id, sgb_series_id: "synthetic-series",
  grams: "10", purchase_date: "2026-12-01", purchase_price: "9000",
};

it("reports merged values once per edit without losing earlier fields", () => {
  const onChange = vi.fn();
  render(<StrictMode><AddGoldFlow members={members} initialValues={{ member_id: members[0].id }} onChange={onChange} onSave={vi.fn()} onCancel={vi.fn()} /></StrictMode>);
  expect(onChange).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: goldCopy.types.sgb, exact: true }));
  expect(onChange).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({ member_id: members[0].id, gold_type: "sgb" }));
  fireEvent.click(screen.getByRole("button", { name: "Continue", exact: true }));
  fireEvent.change(screen.getByLabelText("Grams *"), { target: { value: "12.5" } });
  expect(onChange).toHaveBeenCalledTimes(2);
  expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ member_id: members[0].id, gold_type: "sgb", grams: "12.5" }));
});

it("shows only the supplied error and clears it when removed", () => {
  const props = { members, onSave: vi.fn(), onCancel: vi.fn() };
  const view = render(<AddGoldFlow {...props} error="Could not save this holding." />);
  expect(screen.getAllByRole("alert")).toHaveLength(1);
  expect(screen.getByRole("alert").textContent).toBe("Could not save this holding.");
  view.rerender(<AddGoldFlow {...props} error={null} />);
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("disables Save while saving and restores it for a supplied review", () => {
  const onSave = vi.fn();
  const props = { members, initialStep: 3, initialValues: values, reviewData: sgb, onSave, onCancel: vi.fn() };
  const view = render(<AddGoldFlow {...props} saving />);
  const save = screen.getByRole("button", { name: "Save holding" });
  expect(save).toBeDisabled();
  fireEvent.click(save);
  expect(onSave).not.toHaveBeenCalled();
  view.rerender(<AddGoldFlow {...props} saving={false} />);
  expect(save).toBeEnabled();
  fireEvent.click(save);
  expect(onSave).toHaveBeenCalledExactlyOnceWith(values);
});

it("reaches Save from complete details without reviewData and respects saving", () => {
  const onSave = vi.fn();
  const props = { members, initialStep: 2, initialValues: values, onSave, onCancel: vi.fn() };
  const view = render(<AddGoldFlow {...props} />);
  fireEvent.click(screen.getByRole("button", { name: "Continue", exact: true }));
  expect(screen.getByRole("button", { name: "Save holding" })).toBeEnabled();
  view.rerender(<AddGoldFlow {...props} saving />);
  expect(screen.getByRole("button", { name: "Save holding" })).toBeDisabled();
  view.rerender(<AddGoldFlow {...props} />);
  fireEvent.click(screen.getByRole("button", { name: "Save holding" }));
  expect(onSave).toHaveBeenCalledExactlyOnceWith(values);
});

it("reaches a supplied review even when local details are missing", () => {
  render(<AddGoldFlow members={members} initialStep={2} initialValues={{ gold_type: "sgb" }} reviewData={sgb} onSave={vi.fn()} onCancel={vi.fn()} />);
  fireEvent.click(screen.getByRole("button", { name: "Continue", exact: true }));
  expect(screen.getByTestId("gd-review-value")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Save holding" })).toBeEnabled();
});
