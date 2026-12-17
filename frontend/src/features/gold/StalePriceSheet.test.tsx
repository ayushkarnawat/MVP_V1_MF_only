import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import physical from "./fixtures/gold_holding_physical.json";
import { StalePriceSheet } from "./StalePriceSheet";

afterEach(cleanup);

it("StalePriceSheet_date_field_opens_calendar_and_blocks_typing", () => {
  const onSave = vi.fn();
  const { container } = render(
    <StalePriceSheet open holding={physical.holding as never} onSave={onSave} onClose={vi.fn()} />,
  );
  expect(container.querySelector('input[type="date"]')).toBeNull();
  const input = screen.getByLabelText(/As on/);
  fireEvent.change(input, { target: { value: "2026-01-01" } });
  expect(input).toHaveValue("");

  fireEvent.change(screen.getByLabelText(/Price per gram/), { target: { value: "7500" } });
  fireEvent.click(input);
  const dialog = screen.getByRole("dialog", { name: "Choose date" });
  fireEvent.click(within(dialog).getByRole("button", { name: /^15 / }));
  fireEvent.click(screen.getByRole("button", { name: "Save override" }));
  expect(onSave).toHaveBeenCalledWith(expect.objectContaining({ price_per_g: "7500", as_of: expect.stringMatching(/^\d{4}-\d{2}-15$/) }));
});
