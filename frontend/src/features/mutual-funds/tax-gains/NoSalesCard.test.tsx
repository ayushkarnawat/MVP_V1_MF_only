import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { NoSalesCard } from "./NoSalesCard";
import { noSales } from "../fixtures/taxGainsFixtures";
it("07/4 offers an earlier year only when its rules exist", () => {
  const onYearChange = vi.fn(); const { rerender } = render(<NoSalesCard taxYear={noSales.data.tax_year} availableYears={noSales.data.available_years} onYearChange={onYearChange} />);
  expect(screen.getByTestId("mf-tg-no-sales")).toHaveTextContent("No sales in FY 2026-27 so far"); expect(screen.queryByTestId("mf-tg-prev-year")).toBeNull();
  rerender(<NoSalesCard taxYear="2026-27" availableYears={["2026-27", "2025-26"]} onYearChange={onYearChange} />);
  fireEvent.click(screen.getByTestId("mf-tg-prev-year")); expect(onYearChange).toHaveBeenCalledWith("2025-26");
});
