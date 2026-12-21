import { expect, it } from "vitest";
import { barHeightPx, canAdvance, draftDefaults, heatAlpha, heatSign, lakhLabel, stepState, validateReturn } from "./whatIfLogic";
import { costsPdf, replacementCrestDelta } from "../fixtures/whatIfFixtures";

it("reproduces heat, sign and bar display values", () => {
  expect(heatAlpha("1.70")).toBeCloseTo(0.196875, 6);
  expect(heatAlpha("3.77")).toBeCloseTo(0.339188, 6);
  expect(heatAlpha("-0.27")).toBeCloseTo(0.0985625, 6);
  expect(heatAlpha("11.11")).toBe(0.63);
  expect(heatSign("-0.27")).toBe("neg");
  expect(heatSign("1.70")).toBe("pos");
  expect(barHeightPx("4.358", "4.358")).toBe(80);
});
it("formats lakh labels with string half-up rounding", () => {
  expect(lakhLabel("435844", 2, true)).toBe("+4.36");
  expect(lakhLabel("-27000", 2, true)).toBe("-0.27");
  expect(lakhLabel("44864", 1, false)).toBe("0.4");
  expect(lakhLabel("12500", 2, false)).toBe("0.13");
});
it.each([["-20", "ok"], ["30", "ok"], ["-20.001", "out_of_range"], ["30.001", "out_of_range"], ["", "not_a_number"], ["12abc", "not_a_number"], ["NaN", "not_a_number"]])("validates approved return boundary %s", (text, answer) => expect(validateReturn(text)).toBe(answer));
it("defaults only the horizon and advances only complete steps", () => {
  const draft = draftDefaults();
  expect(draft.keepCagr).toBe(""); expect(draft.switchCagr).toBe(""); expect(draft.horizonYears).toBe("10");
  expect(canAdvance("assumptions", draft, costsPdf.response)).toBe(false);
  expect(canAdvance("assumptions", { ...draft, keepCagr: "11", switchCagr: "13" }, costsPdf.response)).toBe(true);
  expect(canAdvance("sell", draft, costsPdf.response)).toBe(false);
  expect(canAdvance("replace", replacementCrestDelta.draft, replacementCrestDelta.response)).toBe(true);
  expect(canAdvance("replace", replacementCrestDelta.draft, { ...replacementCrestDelta.response, buy_amounts: [] })).toBe(false);
  expect(canAdvance("costs", draft, { ...costsPdf.response, needs_input: [{ kind: "exit_load", scheme_id: "s1", scheme_name: "Beacon" }] })).toBe(false);
  expect(stepState("sell", "costs")).toBe("done"); expect(stepState("costs", "costs")).toBe("on"); expect(stepState("compare", "costs")).toBe("todo");
});
it.each(["0", "31"])("rejects horizon %s before comparison", horizonYears => {
  expect(canAdvance("assumptions", { ...costsPdf.draft, keepCagr: "11", switchCagr: "13", horizonYears }, costsPdf.response)).toBe(false);
});
it("rejects a fourth replacement fund even if an older response was valid", () => {
  const draft = { ...replacementCrestDelta.draft, buys: Array.from({ length: 4 }, (_, i) => ({ scheme_id: `fund-${i}`, pct: "25" })) };
  expect(canAdvance("replace", draft, replacementCrestDelta.response)).toBe(false);
});
