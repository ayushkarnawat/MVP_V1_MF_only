// Packet default: input unit is rupees. The mandated sub-lakh examples have inconsistent divisors; see CODEX REPORT.
import { expect, it } from "vitest";
import { formatCategoryAum } from "./categoryFormat";

it.each([
  ["4100000000000.0000", "₹4.1 L Cr"],
  ["3200000000000", "₹3.2 L Cr"],
  ["90000000000", "₹0.9 L Cr"],
  ["260000000000", "₹2.6 L Cr"],
  [null, "—"],
])("formats the packet rupee example %s as %s", (value, expected) => {
  expect(formatCategoryAum(value)).toBe(expected);
});

it("keeps decimal precision just below the one decimal rounding boundary", () => {
  expect(formatCategoryAum("1049999999999.9999999999")).toBe("₹1.0 L Cr");
});
