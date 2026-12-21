import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Banner } from "./Banner";
import { DataTable } from "./DataTable";
import { Drawer } from "./Drawer";
import { KpiTiles } from "./KpiTiles";
import { ReasonField } from "./ReasonField";
import { Segmented } from "./Segmented";
import { Stepper } from "./Stepper";
import { Switch } from "./Switch";

afterEach(cleanup);

it("ReasonField shows Required and the state 8 hint verbatim", () => {
  const change = vi.fn();
  render(<ReasonField value="" onChange={change} />);
  const field = screen.getByRole("textbox", { name: /Reason for this change/ });
  expect(field).toBeRequired();
  expect(screen.getByText("Required", { exact: true })).toBeVisible();
  expect(screen.getByText("Saved in the audit log with your name, the time, and the value before and after.", { exact: true })).toBeVisible();
  expect(field).toHaveAccessibleDescription("Saved in the audit log with your name, the time, and the value before and after.");
  fireEvent.change(field, { target: { value: "Lower the line after the January stakeholder review" } });
  expect(change).toHaveBeenCalledWith("Lower the line after the January stakeholder review");
});

it("Switch exposes its role, label and checked state and toggles only when enabled", () => {
  const toggle = vi.fn();
  const view = render(<Switch on={false} disabled={false} label="MF Central: Fetch button" onToggle={toggle} />);
  const control = screen.getByRole("switch", { name: "MF Central: Fetch button" });
  expect(control).not.toBeChecked();
  fireEvent.click(control);
  expect(toggle).toHaveBeenCalledTimes(1);
  view.rerender(<Switch on disabled label="MF Central: Fetch button" onToggle={toggle} />);
  expect(control).toBeChecked();
  expect(control).toBeDisabled();
  fireEvent.click(control);
  expect(toggle).toHaveBeenCalledTimes(1);
});

it("Drawer closes on Escape from a focused field", () => {
  const close = vi.fn();
  render(<Drawer title="History" onClose={close}><input aria-label="New value" /></Drawer>);
  expect(screen.getByRole("dialog", { name: "History" })).toHaveAttribute("aria-modal", "true");
  const field = screen.getByRole("textbox", { name: "New value" });
  field.focus();
  fireEvent.keyDown(field, { key: "Escape" });
  expect(close).toHaveBeenCalledTimes(1);
});

it("KpiTiles renders the state 4 labels, values, notes and held tone", () => {
  render(<KpiTiles columns={4} tiles={[
    { key: "differences", label: "Source differences", value: "4", tone: "neutral", note: "linked automatically (T4)" },
    { key: "held", label: "Held folios", value: "1", tone: "neg", note: "waiting for a person (T5)" },
    { key: "units", label: "Units differ", value: "2", tone: "warn", note: "after import (T9)" },
    { key: "stuck", label: "Stuck CAMS requests", value: "3", tone: "warn", note: "older than 7 days" },
  ]} />);
  for (const label of ["Source differences", "Held folios", "Units differ", "Stuck CAMS requests"]) {
    expect(screen.getByText(label, { exact: true })).toBeVisible();
  }
  for (const value of ["4", "1", "2", "3"]) expect(screen.getByText(value, { exact: true })).toBeVisible();
  for (const note of ["linked automatically (T4)", "waiting for a person (T5)", "after import (T9)", "older than 7 days"]) {
    expect(screen.getByText(note, { exact: true })).toBeVisible();
  }
  expect(screen.getByText("Held folios").closest("[data-tone]")).toHaveAttribute("data-tone", "neg");
});

it("Segmented exposes selection and changes the selected value", () => {
  const change = vi.fn();
  render(<Segmented value="changed" onChange={change} items={[
    { value: "changed", label: "Changed · 2" }, { value: "all", label: "All · 84" },
  ]} />);
  expect(screen.getByRole("tab", { name: "Changed · 2" })).toHaveAttribute("aria-selected", "true");
  const all = screen.getByRole("tab", { name: "All · 84" });
  expect(all).toHaveAttribute("aria-selected", "false");
  fireEvent.click(all);
  expect(change).toHaveBeenCalledWith("all");
});

it("Stepper marks the current state 9 step", () => {
  render(<Stepper steps={[
    { label: "Drafted · Ops, 28 Nov", state: "done" },
    { label: "CA approval", state: "current" },
    { label: "Active from 1 Apr 2026 (back-dated rules need the CA)", state: "pending" },
  ]} />);
  const list = screen.getByRole("list");
  const steps = within(list).getAllByRole("listitem");
  expect(steps).toHaveLength(3);
  expect(steps[0]).toHaveTextContent("Drafted · Ops, 28 Nov");
  expect(steps[1]).toHaveTextContent("CA approval");
  expect(steps[1]).toHaveAttribute("aria-current", "step");
  expect(steps[0]).not.toHaveAttribute("aria-current", "step");
  expect(steps[2]).not.toHaveAttribute("aria-current", "step");
  expect(steps[2]).toHaveTextContent("Active from 1 Apr 2026 (back-dated rules need the CA)");
});

it("Banner renders the supplied state 5 warning", () => {
  render(<Banner tone="warn">Kotak is late.</Banner>);
  expect(screen.getByText("Kotak is late.", { exact: true })).toBeVisible();
});

it("DataTable renders headers and cells and offers CSV only with a supplied href", () => {
  const props = { heads: ["Account", "Folio"], rows: [["Family 7f3c", "Alpha Flexi Cap ••••8841"]] };
  const view = render(<DataTable {...props} />);
  const table = screen.getByRole("table");
  expect(within(table).getAllByRole("columnheader").map(cell => cell.textContent)).toEqual(props.heads);
  expect(within(table).getAllByRole("cell").map(cell => cell.textContent)).toEqual(props.rows[0]);
  expect(screen.queryByRole("link")).not.toBeInTheDocument();
  view.rerender(<DataTable {...props} csvHref="/admin/api/quality/export.csv" />);
  // NEW: Export CSV has no mockup; C7 requires owner review in the kit packet.
  expect(screen.getByRole("link", { name: "Export CSV" })).toHaveAttribute("href", "/admin/api/quality/export.csv");
});
