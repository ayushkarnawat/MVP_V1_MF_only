import { useAssetResource, useAssetScope } from "../assets-shared/hooks";
import { assetQuery } from "../assets-shared/api";
import type { RealEstateEstimateQuery, StampDutyQuery } from "./api";
import type { ReadyReckonerResponse, PropertyRemindersResponse, ReminderSettingsResponse, EstimateResponse, GrowthResponse, PinInfo, PropertyResponse, RealEstateDashboard, RealEstatePastResponse, StampDutyEstimate } from "./types";

export function useRealEstateDashboard() {
  const scope = useAssetScope();
  return useAssetResource<RealEstateDashboard>("/real-estate/dashboard?" + assetQuery({ scope }), {
    isEmpty: data => data.properties.length === 0,
    isUnavailable: data => data.properties.length > 0 && data.tiles.current_value === null,
  });
}
export function useProperty(id: string) {
  return useAssetResource<PropertyResponse>("/real-estate/properties/" + encodeURIComponent(id), { isUnavailable: data => data.property.current_value === null });
}
export function usePropertyGrowth(id: string) {
  return useAssetResource<GrowthResponse>("/real-estate/properties/" + encodeURIComponent(id) + "/growth", { isEmpty: data => data.points.length === 0 });
}
export function useRealEstatePast() {
  const scope = useAssetScope();
  return useAssetResource<RealEstatePastResponse>("/real-estate/past?" + assetQuery({ scope }), { isEmpty: data => data.properties.length === 0 });
}
export function useRealEstateEstimate(query: RealEstateEstimateQuery | null) {
  return useAssetResource<EstimateResponse>(query === null ? null : "/real-estate/estimate?" + assetQuery(query), { isEmpty: data => data.estimate === null });
}
export function usePinInfo(pin: string | null) {
  return useAssetResource<PinInfo>(pin === null ? null : "/places/pin/" + encodeURIComponent(pin));
}
export function useStampDuty(query: StampDutyQuery | null) {
  return useAssetResource<StampDutyEstimate>(query === null ? null : "/real-estate/stamp-duty?" + assetQuery(query));
}

export function useReadyReckoner(id: string, zoneCode?: string) {
  return useAssetResource<ReadyReckonerResponse>("/real-estate/properties/" + encodeURIComponent(id) + "/ready-reckoner"
    + (zoneCode ? "?" + assetQuery({ zone_code: zoneCode }) : ""));
}
export function usePropertyReminders(id: string) {
  return useAssetResource<PropertyRemindersResponse>("/real-estate/properties/" + encodeURIComponent(id) + "/reminders");
}
export function useReminderSettings() {
  return useAssetResource<ReminderSettingsResponse>("/assets/reminder-settings");
}
