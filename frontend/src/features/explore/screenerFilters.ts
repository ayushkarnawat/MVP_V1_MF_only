import type { ExplorePlan, ScreenerQuery, ScreenerRisk } from "./types";

export interface ScreenerFilterValues {
  category: string | null; amc: string | null; plan: ExplorePlan;
  costMax: string | null; sizeMin: string | null; ret3yMin: string | null;
  risk: ScreenerRisk | null; historyMin: number | null;
}
export const DEFAULT_SCREENER_FILTERS: ScreenerFilterValues = {
  category: null, amc: null, plan: "direct", costMax: null, sizeMin: null, ret3yMin: null, risk: null, historyMin: null,
};
export const SCREENER_RANGES = {
  size: { min: "0", max: "100000", step: "500" },
  cost: { min: "0", max: "2.5", step: "0.1" },
  ret3y: { min: "0", max: "35", step: "1" },
} as const;
export const SCREENER_HISTORY_YEARS: readonly number[] = [1, 3, 5, 10];

export function toScreenerQuery(values: ScreenerFilterValues, extra?: Pick<ScreenerQuery, "sort" | "dir" | "page" | "size" | "scope">): ScreenerQuery {
  return {
    ...(values.category !== null ? { category: values.category } : {}),
    ...(values.amc !== null ? { amc: values.amc } : {}), plan: values.plan,
    ...(values.costMax !== null ? { cost_max: values.costMax } : {}),
    ...(values.sizeMin !== null ? { size_min: values.sizeMin } : {}),
    ...(values.ret3yMin !== null ? { ret3y_min: values.ret3yMin } : {}),
    ...(values.risk !== null ? { risk: values.risk } : {}),
    ...(values.historyMin !== null ? { history_min: values.historyMin } : {}),
    ...(extra?.sort !== undefined ? { sort: extra.sort } : {}),
    ...(extra?.dir !== undefined ? { dir: extra.dir } : {}),
    ...(extra?.page !== undefined ? { page: extra.page } : {}),
    ...(extra?.size !== undefined ? { size: extra.size } : {}),
    ...(extra?.scope !== undefined ? { scope: extra.scope } : {}),
  };
}
export function activeFilterKeys(values: ScreenerFilterValues): string[] {
  return Object.keys(toScreenerQuery(values)).filter(key => key !== "plan");
}
