import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { UpdateValueSheet } from "./UpdateValueSheet";

afterEach(cleanup);

it("UpdateValueSheet_date_field_opens_calendar_and_blocks_typing", () => {
  const onSave = vi.fn();
  const { container } = render(
    <UpdateValueSheet
      open
      initialValue={{ value: "10000000", as_of: "2026-09-30", source: "self", note: null }}
      estimate={null}
      onSave={onSave}
      onCancel={vi.fn()}
    />,
  );
  expect(container.querySelector('input[type="date"]')).toBeNull();
  const input = screen.getByLabelText("Valuation date *");
  fireEvent.change(input, { target: { value: "2020-01-01" } });
  expect(input).toHaveValue("30/09/2026");

  fireEvent.click(input);
  const dialog = screen.getByRole("dialog", { name: "Choose date" });
  fireEvent.click(within(dialog).getByRole("button", { name: /^15 / }));
  fireEvent.click(screen.getByRole("button", { name: "Save value" }));
  expect(onSave).toHaveBeenCalledWith(expect.objectContaining({ as_of: "2026-09-15" }));
});
