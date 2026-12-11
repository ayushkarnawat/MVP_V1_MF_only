import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "@/lib/apiClient";
import { getToken } from "../auth/session";
import { assetGet, assetQuery, assetWrite } from "../assets-shared/api";
import type { LoanPatch, ReadyReckonerIn, ReadyReckonerUseIn, ReadyReckonerResponse, PropertyRemindersResponse, ReminderSettingsIn, ReminderSettingsResponse, EstimateResponse, GrowthResponse, LoanIn, LoanSolveIn, LoanTermsView, LoanView, PinInfo, PropertyIn, PropertyPatch, PropertyResponse, PropertyType, PropertyValueIn, QuickCaptureIn, RealEstateDashboard, RealEstatePastResponse, RentCheckIn, RentIn, RentResponse, StampDutyEstimate } from "./types";
import type { DuplicatePropertiesResponse, EstimateResponse, GrowthResponse, LoanIn, LoanSolveIn, LoanTermsView, LoanView, PinInfo, PropertyIn, PropertyPatch, PropertyResponse, PropertyType, PropertyValueIn, QuickCaptureIn, RealEstateDashboard, RealEstatePastResponse, RentCheckIn, RentIn, RentResponse, StampDutyEstimate } from "./types";

export interface RealEstateEstimateQuery {
  pin: string;
  type: PropertyType;
  anchor_value: string;
  anchor_date: string;
}
export interface StampDutyQuery {
  state_code: string;
  property_kind: "residential" | "commercial" | "land";
  area_kind: "urban" | "rural" | "metro_cess";
  buyer_kind: "male" | "female" | "joint";
  price: string;
  rr_value?: string | null;
  on?: string;
}

export function getRealEstateDashboard(scope: string): Promise<RealEstateDashboard> {
  return assetGet("/real-estate/dashboard?" + assetQuery({ scope }));
}
export function getProperty(id: string): Promise<PropertyResponse> {
  return assetGet("/real-estate/properties/" + encodeURIComponent(id));
}
export function getPropertyGrowth(id: string): Promise<GrowthResponse> {
  return assetGet("/real-estate/properties/" + encodeURIComponent(id) + "/growth");
}
export function getRealEstatePast(scope: string): Promise<RealEstatePastResponse> {
  return assetGet("/real-estate/past?" + assetQuery({ scope }));
}
export function getRealEstateEstimate(query: RealEstateEstimateQuery): Promise<EstimateResponse> {
  return assetGet("/real-estate/estimate?" + assetQuery(query));
}
export function getStampDuty(query: StampDutyQuery): Promise<StampDutyEstimate | null> {
  return assetGet("/real-estate/stamp-duty?" + assetQuery(query));
}
export function getPinInfo(pin: string): Promise<PinInfo | null> {
  return assetGet("/places/pin/" + encodeURIComponent(pin));
}
export function addProperty(body: PropertyIn): Promise<PropertyResponse> {
  return assetWrite("/real-estate/properties", "POST", body);
}
export function patchProperty(id: string, body: PropertyPatch): Promise<PropertyResponse> {
  return assetWrite("/real-estate/properties/" + encodeURIComponent(id), "PATCH", body);
}
export function postPropertyValuation(id: string, body: PropertyValueIn): Promise<PropertyResponse> {
  return assetWrite("/real-estate/properties/" + encodeURIComponent(id) + "/valuations", "POST", body);
}
export function solveLoan(body: LoanSolveIn): Promise<LoanTermsView> {
  return assetWrite("/loans/solve", "POST", body);
}
export function postPropertyLoan(id: string, body: LoanIn): Promise<LoanView> {
  return assetWrite("/real-estate/properties/" + encodeURIComponent(id) + "/loan", "POST", body);
}
export function postPropertyRent(id: string, body: RentIn): Promise<RentResponse> {
  return assetWrite("/real-estate/properties/" + encodeURIComponent(id) + "/rent", "POST", body);
}
export function postRentCheck(id: string, body: RentCheckIn): Promise<RentResponse> {
  return assetWrite("/real-estate/properties/" + encodeURIComponent(id) + "/rent-check", "POST", body);
}
export function postQuickCaptureProperty(body: QuickCaptureIn): Promise<PropertyResponse> {
  return assetWrite("/assets/quick-capture", "POST", body);
}

function propertyPath(id: string): string {
  return "/real-estate/properties/" + encodeURIComponent(id);
}
export function patchPropertyLoan(id: string, loanId: string, body: LoanPatch): Promise<LoanView> {
  return assetWrite(propertyPath(id) + "/loan/" + encodeURIComponent(loanId), "PATCH", body);
}
// assetWrite supports JSON POST/PATCH only. DELETE has no response body.
async function detailRequest(path: string, method: "DELETE" | "PUT", body?: object): Promise<Response> {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", "Bearer " + token);
  if (body) headers.set("Content-Type", "application/json");
  const response = await cachedFetch(API_BASE_URL + path, { method, headers, ...(body ? { body: JSON.stringify(body) } : {}) });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  invalidateApiCache();
  return response;
}
export async function deletePropertyLoan(id: string, loanId: string): Promise<void> {
  await detailRequest(propertyPath(id) + "/loan/" + encodeURIComponent(loanId), "DELETE");
}
export function getReadyReckoner(id: string, zoneCode?: string): Promise<ReadyReckonerResponse> {
  return assetGet(propertyPath(id) + "/ready-reckoner" + (zoneCode ? "?" + assetQuery({ zone_code: zoneCode }) : ""));
}
export function postReadyReckoner(id: string, body: ReadyReckonerIn): Promise<ReadyReckonerResponse> {
  return assetWrite(propertyPath(id) + "/ready-reckoner", "POST", body);
}
export function useReadyReckoner(id: string, body: ReadyReckonerUseIn): Promise<PropertyResponse> {
  return assetWrite(propertyPath(id) + "/ready-reckoner/use", "POST", body);
}
export function getPropertyReminders(id: string): Promise<PropertyRemindersResponse> {
  return assetGet(propertyPath(id) + "/reminders");
}
export function getReminderSettings(): Promise<ReminderSettingsResponse> {
  return assetGet("/assets/reminder-settings");
}
export async function putReminderSettings(body: ReminderSettingsIn): Promise<ReminderSettingsResponse> {
  return (await detailRequest("/assets/reminder-settings", "PUT", body)).json();
export interface PropertyDuplicatesQuery {
  pin: string;
  type: PropertyType;
  price: string;
  member_ids: string;
}

export function getPropertyDuplicates(query: PropertyDuplicatesQuery): Promise<DuplicatePropertiesResponse> {
  return assetGet("/real-estate/properties/duplicates?" + assetQuery(query), { cache: "no-store" });
}
