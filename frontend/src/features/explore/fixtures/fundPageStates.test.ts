import { expect, it } from "vitest";
import { fitSchema, summarySchema } from "../types";
import consent from "./portfolio_fit_consent_required.json";
import empty from "./portfolio_fit_no_portfolio.json";
import analysing from "./portfolio_fit_no_lookthrough.json";
import missing from "./portfolio_fit_no_disclosure.json";
import partial from "./portfolio_fit_partial.json";
import held from "./summary_held.json";

it("keeps all four unavailable reasons and the partial case in the fit wire shape", () => {
  for (const value of [consent, empty, analysing, missing, partial]) expect(fitSchema.check(value, "fit")).toEqual([]);
  expect([consent.reason, empty.reason, analysing.reason, missing.reason]).toEqual(["consent_required", "no_portfolio", "no_lookthrough", "no_disclosure"]);
  expect(partial.partial).toBe(true);
  expect(partial.portfolio_stocks_counted).toBeLessThan(partial.portfolio_stocks_total);
  expect(partial.caveats).toContain("portfolio_list_truncated");
});
it("keeps the hand-written held summary in the existing summary contract", () => {
  expect(summarySchema.check(held, "held")).toEqual([]);
  expect(held.held).toBe(true);
});
