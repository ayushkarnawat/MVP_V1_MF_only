import { describe, expect, it } from "vitest";
import {
  formatCompactCount,
  formatCrore,
  formatCroreFromRupees,
  formatDate,
  formatPoints,
  formatRatio,
  formatRupees,
  formatSignedPercent,
} from "./exploreFormat";

describe("exploreFormat", () => {
  it("groups compact counts in crore", () => {
    expect(formatCompactCount("123456789012")).toBe("12,345.68 Cr");
  });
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
  it("formats a ratio to fixed digits, half-up, from decimal strings", () => {
    expect(formatRatio("1.1200")).toBe("1.12");
    expect(formatRatio("24.60", 1)).toBe("24.6");
    expect(formatRatio("-1.01")).toBe("-1.01");
    expect(formatRatio("0.125")).toBe("0.13");
    expect(formatRatio("-0.125")).toBe("-0.13");
    expect(formatRatio("0.995")).toBe("1.00");
    expect(formatRatio("-0.001")).toBe("0.00");
    expect(formatRatio("3", 0)).toBe("3");
    expect(formatRatio("9007199254740993.004")).toBe("9007199254740993.00");
    expect(formatRatio(null)).toBe("—");
    expect(formatRatio(undefined)).toBe("—");
    expect(formatRatio("n/a")).toBe("—");
  });
  it("formats percent points without %, signed by default, zero unsigned", () => {
    expect(formatPoints("0.5200")).toBe("+0.52");
    expect(formatPoints("-0.7500")).toBe("-0.75");
    expect(formatPoints("0.0000")).toBe("0.00");
    expect(formatPoints("-0.004")).toBe("0.00");
    expect(formatPoints("0.005")).toBe("+0.01");
    expect(formatPoints("2.10", { digits: 1 })).toBe("+2.1");
    expect(formatPoints("0.5200", { signed: false })).toBe("0.52");
    expect(formatPoints("-0.5200", { signed: false })).toBe("-0.52");
    expect(formatPoints(null)).toBe("—");
    expect(formatPoints("")).toBe("—");
  });
  it("converts rupees to whole crore with Indian grouping, no symbol", () => {
    expect(formatCroreFromRupees("9800000000.00")).toBe("980");
    expect(formatCroreFromRupees("981200000000")).toBe("98,120");
    expect(formatCroreFromRupees("-130000000.00")).toBe("-13");
    expect(formatCroreFromRupees("500000000.00", { signed: true })).toBe("+50");
    expect(formatCroreFromRupees("-500000000.00", { signed: true })).toBe("-50");
    expect(formatCroreFromRupees("15000000")).toBe("2");
    expect(formatCroreFromRupees("14999999.99")).toBe("1");
    expect(formatCroreFromRupees("4000000")).toBe("0");
    expect(formatCroreFromRupees("4000000", { signed: true })).toBe("0");
    expect(formatCroreFromRupees("10000000000000000")).toBe("1,00,00,00,000");
    expect(formatCroreFromRupees(null)).toBe("—");
    expect(formatCroreFromRupees("n/a")).toBe("—");
  });
  it("formats a compact count like compact rupees without the symbol", () => {
    expect(formatCompactCount("12100000.0000")).toBe("1.21 Cr");
    expect(formatCompactCount("842000.0000")).toBe("8.42 L");
    expect(formatCompactCount("4010")).toBe("4,010");
    expect(formatCompactCount("-842000")).toBe("-8.42 L");
    expect(formatCompactCount("0")).toBe("0");
    expect(formatCompactCount(null)).toBe("—");
    expect(formatCompactCount("n/a")).toBe("—");
  });
});
