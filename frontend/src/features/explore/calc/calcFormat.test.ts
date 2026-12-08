import { expect, it } from "vitest";
import { formatAxisMonth, ordinal } from "./calcFormat";
import { gainPct, isFallBeyondFivePct } from "./replay";

it("builds ordinals for the SIP day list", () => {
  expect([1, 2, 3, 4, 5, 11, 12, 13, 21, 22, 23, 28].map(ordinal)).toEqual([
    "1st", "2nd", "3rd", "4th", "5th", "11th", "12th", "13th", "21st", "22nd", "23rd", "28th",
  ]);
});
it("formats a month for the chart and tiles", () => {
  expect(formatAxisMonth("2026-03")).toBe("Mar 2026");
  expect(formatAxisMonth("2026-03-05")).toBe("Mar 2026");
});
it("rounds the gain percentage half away from zero without floats", () => {
  expect(gainPct("3750", "15000")).toBe("25");
  expect(gainPct("1", "8")).toBe("13");
  expect(gainPct("-1", "8")).toBe("-13");
  expect(gainPct("-1", "1000")).toBe("0");
  expect(gainPct(null, "100")).toBeNull();
  expect(gainPct("5", "0")).toBeNull();
});
it("flags only a fall deeper than five percent", () => {
  expect(isFallBeyondFivePct("-5")).toBe(false);
  expect(isFallBeyondFivePct("-5.0001")).toBe(true);
  expect(isFallBeyondFivePct("0")).toBe(false);
});
