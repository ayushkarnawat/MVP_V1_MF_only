import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { SgbStep } from "./SgbStep";

afterEach(cleanup);

it("SgbStep_date_field_opens_calendar_and_blocks_typing", () => {
  const onChange = vi.fn();
  const series = {
    id: "sgb-1",
    name: "SGB 2023-24 Series I",
    isin: "INE000000000",
    issue_date_derived: false,
    issue_date: "2026-09-01",
    issue_price: "5926",
    online_price: "5876",
    rate_pct: "2.5",
    maturity_date: "2031-09-01",
    first_premature_date: "2028-09-01",
  };
  const { container } = render(
    <SgbStep
      value={{ series, sgb_series_id: series.id, purchase_date: "2026-09-01", grams: "5" }}
      onSearch={vi.fn().mockResolvedValue({ series: [series] })}
      onChange={onChange}
    />,
  );
  expect(container.querySelector('input[type="date"]')).toBeNull();
  const purchaseInput = screen.getByLabelText("Purchase date");
  fireEvent.change(purchaseInput, { target: { value: "2026-01-01" } });
  expect(onChange).not.toHaveBeenCalled();

  fireEvent.click(purchaseInput);
  const dialog = screen.getByRole("dialog", { name: "Choose date" });
  fireEvent.click(within(dialog).getByRole("button", { name: /^15 / }));
  expect(onChange).toHaveBeenLastCalledWith(expect.objectContaining({ purchase_date: "2026-09-15" }));
});
