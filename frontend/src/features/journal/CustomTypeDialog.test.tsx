import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { CustomTypeDialog } from "./CustomTypeDialog";
import { CUSTOM_TYPE } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";
it("state 8 creates Insurance review with a palette key and three starting headings", () => {
  const onCreate = vi.fn();
  render(<CustomTypeDialog onCreate={onCreate} onClose={vi.fn()} />);
  expect(screen.getByTestId("mf-02-type-dialog")).toHaveAttribute("role", "dialog");
  expect(screen.getByRole("heading", { name: "New note type" })).toBeInTheDocument();
  expect(screen.getByText(copy.customTypeBody)).toBeInTheDocument();
  for (const label of ["Name", "Colour", "(optional)"]) expect(screen.getByText(label)).toBeInTheDocument();
  expect(screen.getByText(/Start each note with these headings/)).toBeInTheDocument();
  fireEvent.change(screen.getByTestId("mf-02-type-name"), { target: { value: "Insurance review" } });
  fireEvent.click(screen.getByTestId("mf-02-type-colour").querySelector('[data-colour="pink"]')!);
  fireEvent.change(screen.getByTestId("mf-02-type-headings"), { target: { value: CUSTOM_TYPE.headings.join("\n") } });
  fireEvent.click(screen.getByTestId("mf-02-type-create"));
  expect(onCreate).toHaveBeenCalledWith({ name: "Insurance review", colour: "pink", headings: ["Policy and insurer", "Premium and renewal date", "What I decided"] });
});
it("Cancel and Escape close without creating a type", () => {
  const onClose = vi.fn(), onCreate = vi.fn();
  render(<CustomTypeDialog onCreate={onCreate} onClose={onClose} />);
  fireEvent.keyDown(screen.getByTestId("mf-02-type-dialog"), { key: "Escape" });
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(onClose).toHaveBeenCalledTimes(2);
  expect(onCreate).not.toHaveBeenCalled();
});
