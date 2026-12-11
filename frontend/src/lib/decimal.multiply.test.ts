import { describe, expect, it } from "vitest";
import { multiplyDecimalStrings } from "./decimal";

describe("multiplyDecimalStrings", () => {
  it.each([
    ["15200.01", "54.96", "835392.5496"],
    ["0.1", "0.2", "0.02"],
    ["9007199254740993.01", "10.00", "90071992547409930.1"],
    ["-2.50", "+0.40", "-1"],
    ["0", "12.34", "0"],
  ])("multiplies %s by %s exactly", (a, b, result) => {
    expect(multiplyDecimalStrings(a, b)).toBe(result);
  });
  it("rejects invalid input instead of treating it as zero", () => {
    expect(() => multiplyDecimalStrings("wrong", "2")).toThrow();
  });
});

import { roundToPaise } from "./decimal";
describe("roundToPaise", () => {
  it.each([
    ["79327.77092", "79327.77"],
    ["0.005", "0.01"],
    ["1.994", "1.99"],
    ["10", "10.00"],
    ["7.1", "7.10"],
    ["-0.005", "-0.01"],
    ["99.999", "100.00"],
  ])("rounds %s to %s", (input, out) => { expect(roundToPaise(input)).toBe(out); });
  it("rejects invalid input", () => { expect(() => roundToPaise("x")).toThrow(); });
});
