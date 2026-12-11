import type { GoldBenchmarkResponse, GoldSplitsResponse } from "./types";
import { useAssetResource, useAssetScope } from "../assets-shared/hooks";
import { assetQuery } from "../assets-shared/api";
import { useDebouncedValue } from "../explore/useDebouncedValue";
import type { GoldDashboard, GoldHoldingDetail, GoldPastResponse, GoldRatesResponse, GoldRemindersResponse, SgbSeriesResponse } from "./types";

export function useGoldDashboard() {
  const scope = useAssetScope();
  return useAssetResource<GoldDashboard>("/gold/dashboard?" + assetQuery({ scope }), { isEmpty: data => data.holdings.length === 0 });
}
export function useGoldHolding(id: string) {
  return useAssetResource<GoldHoldingDetail>("/gold/holdings/" + encodeURIComponent(id), { isUnavailable: data => data.holding.status === "unavailable" });
}
export function useGoldPast() {
  const scope = useAssetScope();
  return useAssetResource<GoldPastResponse>("/gold/past?" + assetQuery({ scope }), { isEmpty: data => data.holdings.length === 0 });
}
export function useGoldReminders(id: string) {
  return useAssetResource<GoldRemindersResponse>("/gold/holdings/" + encodeURIComponent(id) + "/reminders", { isEmpty: data => data.reminders.length === 0 });
}
export function useSgbSeriesSearch(q: string) {
  const debounced = useDebouncedValue(q, 300);
  return useAssetResource<SgbSeriesResponse>("/gold/sgb-series?" + assetQuery({ q: debounced }), { isEmpty: data => data.series.length === 0 });
}
export function useGoldRates(from: string, to: string) {
  return useAssetResource<GoldRatesResponse>("/metals/rates?" + assetQuery({ metal: "gold", from, to, purity: "24k" }), { isEmpty: data => data.rates.length === 0 });
}

export function useGoldBenchmark() {
  const scope = useAssetScope();
  return useAssetResource<GoldBenchmarkResponse>("/gold/benchmark?" + assetQuery({ scope }));
}
export function useGoldSplits(id: string | null) {
  return useAssetResource<GoldSplitsResponse>(id === null ? null : "/gold/holdings/" + encodeURIComponent(id) + "/splits");
}
