import { describe, expect, it } from "vitest";
import { formatCrore, formatDate, formatRupees, formatSignedPercent } from "./exploreFormat";

describe("exploreFormat", () => {
  it("groups rupees in Indian notation without losing large decimal strings", () => {
    expect(formatRupees("12345678.50")).toBe("₹1,23,45,679");
    expect(formatRupees("9007199254740993")).toBe("₹9,00,71,99,25,47,40,993");
    expect(formatRupees(null)).toBe("—");
  });
  it("uses signed percentages and the existing zero and missing conventions", () => {
    expect(formatSignedPercent("12.34")).toBe("+12.3%");
    expect(formatSignedPercent("-12.34", 2)).toBe("-12.34%");
    expect(formatSignedPercent("0")).toBe("0.0%");
    expect(formatSignedPercent(null)).toBe("—");
  });
  it("uses the app date format", () => {
    expect(formatDate("2026-11-06")).toBe("06 Nov 2026");
    expect(formatDate(null)).toBe("—");
  });
  it("prints whole crore in Indian grouping, half-up on the first fractional digit, from decimal strings", () => {
    expect(formatCrore("98120.0000")).toBe("98,120");
    expect(formatCrore("100000")).toBe("1,00,000");
    expect(formatCrore("999")).toBe("999");
    expect(formatCrore("1234.5")).toBe("1,235");
    expect(formatCrore("1234.49")).toBe("1,234");
    expect(formatCrore("9007199254740993.4")).toBe("9,00,71,99,25,47,40,993");
    expect(formatCrore(null)).toBe("—");
    expect(formatCrore(undefined)).toBe("—");
    expect(formatCrore("n/a")).toBe("—");
  });
});
