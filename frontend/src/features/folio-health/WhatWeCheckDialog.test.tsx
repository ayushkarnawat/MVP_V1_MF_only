import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { WhatWeCheckDialog } from "./WhatWeCheckDialog";
it("uses the exact FH source capability table", () => {
  render(<WhatWeCheckDialog onClose={vi.fn()} />);
  const dialog = screen.getByTestId("mf-fh-check-dialog");
  expect(dialog).toHaveAttribute("role", "dialog");
  expect(dialog).toHaveAttribute("aria-modal", "true");
  expect(screen.getByText("What we check, and from where")).toBeInTheDocument();
  expect(screen.getByText("Each check uses the newest source that can answer it.")).toBeInTheDocument();
  expect(within(dialog).getAllByRole("row").map(row => Array.from(row.querySelectorAll("th,td")).map(cell => cell.textContent))).toEqual([
    ["Check", "Detailed CAS", "Summary CAS", "MF Central"],
    ["Nominee yes / no", "Yes", "No", "Yes"], ["Nominee names and shares", "Yes", "No", "No"],
    ["KYC", "OK / NOT OK", "OK / NOT OK", "Full status"],
    ["Email per folio", "The request email, for all folios in it", "Same", "Yes"],
    ["Mobile per folio", "No", "No", "Yes (summary fetch)"], ["Missing folio", "Yes", "Yes", "Yes"],
  ]);
});
it("Got it and Escape close; focus stays in the dialog", () => {
  const onClose = vi.fn();
  render(<><button type="button">Outside</button><WhatWeCheckDialog onClose={onClose} /></>);
  const dialog = screen.getByTestId("mf-fh-check-dialog");
  const gotIt = screen.getByTestId("mf-fh-check-got-it");
  expect(gotIt).toHaveTextContent("Got it");
  gotIt.focus();
  fireEvent.keyDown(dialog, { key: "Tab" });
  const focusable = dialog.querySelectorAll<HTMLElement>("button, [href], input, select, textarea, [tabindex=\"0\"]");
  expect(document.activeElement).toBe(focusable[0]);
  fireEvent.keyDown(dialog, { key: "Tab", shiftKey: true });
  expect(document.activeElement).toBe(focusable[focusable.length - 1]);
  fireEvent.keyDown(dialog, { key: "Escape" });
  expect(onClose).toHaveBeenCalledOnce();
  fireEvent.click(gotIt);
  expect(onClose).toHaveBeenCalledTimes(2);
});
