import { expect, it } from "vitest";
import { calcSeriesSchema, fitConsentSchema, fitSchema, overviewSchema, searchSchema } from "./types";
import search from "./fixtures/search.json";
import series from "./fixtures/calc_series.json";

it("rejects numeric money, non-ISO dates, and unknown reason and option codes", () => {
  const bad = structuredClone(search) as unknown as Record<string, unknown>;
  bad.all_funds = [{ ...search.all_funds[0], nav: 12.34 }];
  expect(searchSchema.check(bad, "search").length).toBeGreaterThan(0);
  expect(searchSchema.check({ ...search, all_funds: [{ ...search.all_funds[0], option: "idcw" }] }, "search").length).toBeGreaterThan(0);
  expect(calcSeriesSchema.check({ ...series, as_of: "15 April" }, "series").length).toBeGreaterThan(0);
  expect(calcSeriesSchema.check({ ...series, as_of: "2026-02-31" }, "series").length).toBeGreaterThan(0);
  expect(fitSchema.check({ status: "unavailable", reason: "guess", as_of: null, computed_at: "2026-12-07T06:00:00Z" }, "fit").length).toBeGreaterThan(0);
});

it("accepts only backend unavailable reasons and current consent payloads", () => {
  for (const reason of ["consent_required", "no_portfolio", "no_lookthrough", "no_disclosure"]) {
    expect(fitSchema.check({ status: "unavailable", reason, as_of: null, computed_at: "2026-12-07T06:00:00Z" }, "fit")).toEqual([]);
  }
  expect(fitConsentSchema.check({ document_type: "explore_portfolio_fit", document_version: "1", content: "Example consent", accepted: false }, "consent")).toEqual([]);
  expect(overviewSchema.check({ facts: { nav: 10 } }, "overview").length).toBeGreaterThan(0);
});
