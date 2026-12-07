import { describe, expect, it } from "vitest";
import { formatDate, formatRupees, formatSignedPercent } from "./exploreFormat";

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
});
