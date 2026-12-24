import { describe, expect, it } from "vitest";
import { shortFundName } from "./shortFundName";

describe("shortFundName", () => {
  it.each([
    ["Axis Bluechip Fund - Direct Plan - Growth", "Axis Bluechip Fund"],
    ["Axis Bluechip Fund - Regular Plan - Growth", "Axis Bluechip Fund - Regular Plan - Growth"],
    ["ABC Fund - Direct Plan - IDCW", "ABC Fund - Direct Plan - IDCW"],
    ["Axis Bluechip Fund - Direct Plan - Growth Option", "Axis Bluechip Fund"],
    ["Axis Bluechip Fund - Direct Plan - Growth Plan", "Axis Bluechip Fund"],
    ["Axis Bluechip Fund  -  direct plan  -  growth", "Axis Bluechip Fund"],
  ])("shortFundName(%s) -> %s", (input, expected) => {
    expect(shortFundName(input)).toBe(expected);
  });

  it("two funds that differ only in plan stay different", () => {
    const direct = shortFundName("Axis Bluechip Fund - Direct Plan - Growth");
    const regular = shortFundName("Axis Bluechip Fund - Regular Plan - Growth");
    expect(direct).not.toBe(regular);
    expect(direct).toBe("Axis Bluechip Fund");
    expect(regular).toBe("Axis Bluechip Fund - Regular Plan - Growth");
  });
});
