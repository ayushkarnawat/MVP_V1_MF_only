import { expect, it } from "vitest";
import { activeFilterKeys, DEFAULT_SCREENER_FILTERS, SCREENER_HISTORY_YEARS, SCREENER_RANGES, toScreenerQuery, type ScreenerFilterValues } from "./screenerFilters";

it("defaults to direct with every optional filter off and pins control ranges", () => {
  expect(DEFAULT_SCREENER_FILTERS).toEqual({ category: null, amc: null, plan: "direct", costMax: null, sizeMin: null, ret3yMin: null, risk: null, historyMin: null });
  expect(SCREENER_RANGES).toEqual({ size: { min: "0", max: "100000", step: "500" }, cost: { min: "0", max: "2.5", step: "0.1" }, ret3y: { min: "0", max: "35", step: "1" } });
  expect(SCREENER_HISTORY_YEARS).toEqual([1, 3, 5, 10]);
});
it("includes only set allow-listed filters and always includes plan", () => {
  expect(toScreenerQuery(DEFAULT_SCREENER_FILTERS)).toEqual({ plan: "direct" });
  expect(toScreenerQuery({ category: "flexi_cap", amc: "a/b", plan: "regular", costMax: "1.0", sizeMin: "1000", ret3yMin: "15", risk: "high", historyMin: 3 })).toEqual({ category: "flexi_cap", amc: "a/b", plan: "regular", cost_max: "1.0", size_min: "1000", ret3y_min: "15", risk: "high", history_min: 3 });
});
it("adds only defined extra keys and drops runtime foreign keys from both inputs", () => {
  const values = { ...DEFAULT_SCREENER_FILTERS, hide_held: true } as ScreenerFilterValues;
  const extra = { sort: "ret_3y", dir: "desc", page: 2, size: 25, scope: "family", hide_held: true } as const;
  expect(toScreenerQuery(values, extra)).toEqual({ plan: "direct", sort: "ret_3y", dir: "desc", page: 2, size: 25, scope: "family" });
  expect(toScreenerQuery(values, { page: undefined })).toEqual({ plan: "direct" });
});
it("returns active filter keys in backend order without plan", () => {
  expect(activeFilterKeys(DEFAULT_SCREENER_FILTERS)).toEqual([]);
  expect(activeFilterKeys({ category: "flexi_cap", amc: "a/b", plan: "regular", costMax: "1.0", sizeMin: "1000", ret3yMin: "15", risk: "high", historyMin: 3 })).toEqual(["category", "amc", "cost_max", "size_min", "ret3y_min", "risk", "history_min"]);
});
