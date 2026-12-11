import { assetGet, assetQuery, assetWrite } from "../assets-shared/api";
import type { GoldDashboard, GoldHoldingDetail, GoldHoldingIn, GoldHoldingPatch, GoldPastResponse, GoldPriceOverrideIn, GoldRatesResponse, GoldRemindersResponse, SgbSeriesResponse } from "./types";

export function getGoldDashboard(scope: string, signal?: AbortSignal): Promise<GoldDashboard> {
  return assetGet("/gold/dashboard?" + assetQuery({ scope }), { signal });
}
export function getGoldHolding(id: string): Promise<GoldHoldingDetail> {
  return assetGet("/gold/holdings/" + encodeURIComponent(id));
}
export function getGoldPast(scope: string): Promise<GoldPastResponse> {
  return assetGet("/gold/past?" + assetQuery({ scope }));
}
export function getGoldReminders(id: string): Promise<GoldRemindersResponse> {
  return assetGet("/gold/holdings/" + encodeURIComponent(id) + "/reminders");
}
export function searchSgbSeries(q: string): Promise<SgbSeriesResponse> {
  return assetGet("/gold/sgb-series?" + assetQuery({ q }));
}
export function getGoldRates(from: string, to: string, purity: "24k" | "22k" | "18k" | "14k" = "24k"): Promise<GoldRatesResponse> {
  return assetGet("/metals/rates?" + assetQuery({ metal: "gold", from, to, purity }));
}
export function addGoldHolding(body: GoldHoldingIn): Promise<GoldHoldingDetail> {
  return assetWrite("/gold/holdings", "POST", body);
}
export function patchGoldHolding(id: string, body: GoldHoldingPatch): Promise<GoldHoldingDetail> {
  return assetWrite("/gold/holdings/" + encodeURIComponent(id), "PATCH", body);
}
export function postGoldPriceOverride(id: string, body: GoldPriceOverrideIn): Promise<GoldHoldingDetail> {
  return assetWrite("/gold/holdings/" + encodeURIComponent(id) + "/price-override", "POST", body);
}

export function searchGoldSchemes(q: string): Promise<import("./types").GoldSchemesResponse> {
  return assetGet("/gold/schemes?" + assetQuery({ q }));
}
export function quickCaptureGold(body: import("./types").GoldQuickCaptureIn): Promise<GoldHoldingDetail> {
  return assetWrite("/gold/quick-capture", "POST", body);
}
export function getGoldRoughPrompts(member_id: string): Promise<import("./types").GoldRoughPromptsResponse> {
  return assetGet("/gold/rough-prompts?" + assetQuery({ member_id }));
}
export function refineGoldRoughEntry(body: import("./types").GoldRoughRefineIn): Promise<import("./types").GoldRoughPromptsResponse> {
  return assetWrite("/gold/rough-refine", "POST", body);
}
export function saveGoldLocker(body: import("./types").GoldLockerIn): Promise<import("./types").GoldLockerResponse> {
  return assetWrite("/gold/locker", "POST", body);
}
