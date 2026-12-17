import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { GoldPurchaseStep } from "./GoldPurchaseStep";

afterEach(cleanup);

it("GoldPurchaseStep_date_field_opens_calendar_and_blocks_typing", () => {
  const onChange = vi.fn();
  const { container } = render(
    <GoldPurchaseStep
      purchases={[{ date: "2026-09-01", units: "1", price: "7000", amount: "7000" }]}
      totals={{ units: "1", amount: "7000", average_price: "7000" }}
      onChange={onChange}
      onBack={vi.fn()}
      onReview={vi.fn()}
    />,
  );
  expect(container.querySelector('input[type="date"]')).toBeNull();
  const input = screen.getByTestId("qf-date-input");
  fireEvent.change(input, { target: { value: "2026-01-01" } });
  expect(onChange).not.toHaveBeenCalled();

  fireEvent.click(input);
  const dialog = screen.getByRole("dialog", { name: "Choose date" });
  fireEvent.click(within(dialog).getByRole("button", { name: /^15 / }));
  expect(onChange).toHaveBeenCalledWith([
    { date: "2026-09-15", units: "1", price: "7000", amount: "7000" },
  ]);
});
