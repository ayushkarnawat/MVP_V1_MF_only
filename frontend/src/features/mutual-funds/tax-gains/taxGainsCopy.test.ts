import { expect, it } from "vitest";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import { report, unknownDates, noSales } from "../fixtures/taxGainsFixtures";
it("uses exact approved additions, including plural and upload-only recovery", () => {
  expect([TAX_GAINS_COPY.unknownMany, TAX_GAINS_COPY.unknownDetail, TAX_GAINS_COPY.loading, TAX_GAINS_COPY.error, TAX_GAINS_COPY.retry]).toEqual([
    "{n} sales can't be counted yet.", "{fund} units were in {member}'s opening balance, so the statement has no purchase date or cost. Upload an older statement that covers the purchase.",
    "Loading your gains…", "We couldn't load your gains.", "Try again",
  ]);
  expect(TAX_GAINS_COPY.createReport).toBe("Create report"); expect(TAX_GAINS_COPY.unknownDetail).not.toContain("enter the date and cost");
});
it("keeps counted totals unchanged when a separate unknown sale is present", () => {
  expect(unknownDates.data.tiles).toEqual(report.data.tiles);
  expect(unknownDates.data.parts.flatMap(p => p.unknown)).toHaveLength(1);
  expect(noSales.data.available_years).not.toContain("2025-26"); expect(noSales.data.has_sales).toBe(false);
});
