import { expect, it } from "vitest";
import { assumptionsEmpty, blockedUnits, comparePdf, costsPdf, exitLoadUnknown, familyScope, replacementCrestDelta, sellStepBeacon, slabMissing } from "../fixtures/whatIfFixtures";
it("pins known-answer server strings and named withheld states", () => {
  expect(costsPdf.response.costs).toMatchObject({ tax_total: "27420", reinvestable: "971221", total_costs: "28779" });
  expect(comparePdf.response.result?.rows.at(-1)).toMatchObject({ keep: "2574946", switch: "3010790", difference: "435844" });
  expect(comparePdf.response.result?.grid[2][3]).toBe("435844");
  expect(comparePdf.response.result?.projection[1]).toBe("44864");
  expect(blockedUnits.response.blocked.map(x => x.reason)).toEqual(["elss_lock_in", "unknown_date", "pledged"]);
  expect(assumptionsEmpty.draft).toMatchObject({ keepCagr: "", switchCagr: "", horizonYears: "10" });
  expect(exitLoadUnknown.response.costs).toBeNull(); expect(slabMissing.response.result).toBeNull(); expect(familyScope.member).toBeNull();
  for (const fixture of [sellStepBeacon, replacementCrestDelta, costsPdf, assumptionsEmpty]) {
    expect(fixture.draft.keepCagr).toBe(""); expect(fixture.draft.switchCagr).toBe("");
  }
});
