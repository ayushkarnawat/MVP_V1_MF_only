import { expect, it } from "vitest";
import { canAdvance, draftRequest, lakhLabel } from "./whatIfLogic";
import { comparePdf, costsPdf, replacementCrestDelta, sellStepBeacon } from "../fixtures/whatIfFixtures";

it("builds exact requests without supplying missing returns or accepting invalid input", () => {
  expect(draftRequest({ ...comparePdf.draft, keepCagr: "11.123456789", switchCagr: "-0.25" }, "2026-11-20")).toMatchObject({ keep_cagr: "0.11123456789", switch_cagr: "-0.0025", sale_date: "2026-11-20" });
  expect(draftRequest(costsPdf.draft)?.keep_cagr).toBeNull();
  expect(draftRequest({ ...costsPdf.draft, memberId: null })).toBeNull();
  expect(draftRequest({ ...costsPdf.draft, sells: [{ ...costsPdf.draft.sells[0], value: "12abc" }] })).toBeNull();
  expect(draftRequest({ ...costsPdf.draft, horizonYears: "1.5" })).toBeNull();
});

it("refuses stale replacement amounts, withheld costs and sales without selected lots", () => {
  expect(canAdvance("replace", { ...replacementCrestDelta.draft, buys: [{ scheme_id: "different", pct: "100" }] }, replacementCrestDelta.response)).toBe(false);
  expect(canAdvance("replace", { ...replacementCrestDelta.draft, buys: [{ ...replacementCrestDelta.draft.buys[0], pct: "59" }, replacementCrestDelta.draft.buys[1]] }, replacementCrestDelta.response)).toBe(false);
  expect(canAdvance("costs", costsPdf.draft, { ...costsPdf.response, withheld: { reason: "slab_missing", text: "add your slab" } })).toBe(false);
  expect(canAdvance("sell", sellStepBeacon.draft, { ...sellStepBeacon.response, lots: [] })).toBe(false);
});

it("rounds very large lakh labels and signed zero without floating point", () => {
  expect(lakhLabel("900719925474099312500", 2, true)).toBe("+9007199254740993.13");
  expect(lakhLabel("-1", 2, true)).toBe("0.00");
});
