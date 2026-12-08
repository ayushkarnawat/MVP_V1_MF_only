import { expect, it } from "vitest";
import { formatCategoryAum } from "./categoryFormat";

it.each([
  // aum is rupees lakh (AMFI AAUM as stored): L Cr = value / 1e7, Cr = value / 100.
  ["41000000.0000", "₹4.1 L Cr"],
  ["32000000", "₹3.2 L Cr"],
  ["9000000", "₹0.9 L Cr"],
  ["26000000", "₹2.6 L Cr"],
  [null, "—"],
])("formats the rupees lakh example %s as %s", (value, expected) => {
  expect(formatCategoryAum(value)).toBe(expected);
});

it("keeps decimal precision just below the one decimal rounding boundary", () => {
  expect(formatCategoryAum("10499999.9999999999")).toBe("₹1.0 L Cr");
});
