import type { ValuationSource } from "../assets-shared/SourceBadge.props";

export type PropertyType = "flat" | "house" | "plot" | "office" | "shop" | "commercial_other"
  | "agricultural" | "non_agricultural" | "land_other" | "residential_other";

export interface PropertyView {
  id: string;
  name: string;
  group: string | null;
  type: string | null;
  pin: string | null;
  locality: string | null;
  occupancy: string | null;
  possession_status: string | null;
  value_mode: "fixed" | "follow_index";
  share_pct: string;
  current_value: string | null;
  invested: string;
  loans: string | null;
  net_value: string | null;
  annual_rent: string;
  appreciation_pct: string | null;
  source_label: string | null;
  as_of: string | null;
  revised: boolean;
  lower_confidence: boolean;
  needs_worth_about_today: boolean;
  performance_eligible: boolean;
}

export interface RealEstateTiles {
  current_value: string | null;
  invested: string;
  loans: string | null;
  net_value: string | null;
  annual_rent: string;
  appreciation_pct: string | null;
  excluded_count: number;
  excluded_value: string;
}

export interface RealEstateDashboard {
  as_of: string;
  scope: string;
  tiles: RealEstateTiles;
  properties: PropertyView[];
}

export interface ValuationView {
  value: string;
  as_of: string;
  source: string;
  note: string | null;
}

export interface EstimateView {
  value: string;
  source_label: string;
  as_of: string;
  revised: boolean;
  lower_confidence: boolean;
  residential_index_guide: boolean;
  disclaimer: string;
}

export interface EstimateResponse { estimate: EstimateView | null }

export interface ReadyReckonerReference {
  rr_source: "placeholder" | "delhi_circle_rates" | "typed";
  value: string | null;
  difference_percent: string | null;
  label: string;
}

export interface OwnerView {
  member_id: string | null;
  name: string | null;
  share_pct: string;
  relation: string | null;
}

export interface PropertyResponse {
  // Optional for the original golden payloads, before these additive fields.
  loans?: LoanView[];
  rent?: RentResponse | null;
  owners?: OwnerView[];
  property: PropertyView;
  valuations: ValuationView[];
  estimate_preview: EstimateView | null;
  possible_duplicate_of: string[];
  ready_reckoner: ReadyReckonerReference | null;
}

export interface GrowthPoint {
  date: string;
  gross_value: string | null;
  net_value: string | null;
  invested: string;
  estimated: boolean;
}

export interface GrowthResponse { property_id: string; points: GrowthPoint[] }

export interface OwnerIn {
  member_id?: string | null;
  external_label?: string | null;
  share_pct: string;
}

export interface CapitalItemIn {
  amount: string;
  flow_date: string;
  note?: string | null;
}

export interface DuplicatePropertiesResponse {
  properties: { id: string; name: string; type: string; pin: string | null; invested: string }[];
}

export interface PropertyIn {
  type: PropertyType;
  pin: string;
  purchase_price: string;
  purchase_month: string;
  stamp_duty?: string | null;
  area_sqft?: string | null;
  capital_items?: CapitalItemIn[];
  member_id?: string | null;
  name?: string | null;
  locality?: string | null;
  owners?: OwnerIn[] | null;
  worth_about_today?: string | null;
  value_mode?: "fixed" | "follow_index" | null;
  occupancy?: "self_occupied" | "rented" | "vacant";
  possession_status?: "ready" | "under_construction";
}

export interface PropertyPatch {
  name?: string;
  locality?: string;
  occupancy?: PropertyIn["occupancy"];
  possession_status?: PropertyIn["possession_status"];
  value_mode?: "fixed" | "follow_index";
  owners?: OwnerIn[];
}

export interface PropertyValueIn {
  value: string;
  as_of: string;
  source: Exclude<ValuationSource, "index_estimate" | "jeweller_quote">;
  note?: string | null;
}

export interface LoanSolveIn {
  amount?: string | null;
  emi?: string | null;
  rate?: string | null;
  months?: number | null;
}

export interface LoanTermsView { amount: string; emi: string; rate: string; months: number }

export interface LoanIn extends LoanSolveIn {
  first_emi_date: string;
  lender?: string | null;
  kind?: "home_loan" | "top_up" | "lap";
  borrower_share_pct?: string | null;
  outstanding?: string | null;
  as_on?: string | null;
  source?: "manual" | "certificate";
}

export interface LoanView {
  amount: string | null;
  emi: string | null;
  rate: string | null;
  months: number | null;
  id: string;
  first_emi_date: string | null;
  borrower_share_pct: string | null;
  outstanding: string | null;
  as_on: string;
  source: string;
  source_label: string;
  ltv: string | null;
}

export interface RentIn {
  kind?: "rent" | "maintenance" | "property_tax" | "insurance" | "repairs";
  amount: string;
  from_date: string;
  to_date?: string | null;
  frequency?: "monthly" | "annual";
  deposit?: string;
  escalation_pct?: string;
  renewal_months?: number;
  vacancy_months_per_year?: number;
}

export interface RentCheckIn {
  action: "same" | "changed" | "vacant";
  from_date: string;
  amount?: string | null;
}

export interface RentItemView {
  kind: string;
  amount: string;
  from_date: string;
  to_date: string | null;
  frequency: string;
  deposit: string;
  escalation_pct: string;
  renewal_months: number;
  vacancy_months_per_year: number;
}

export interface RentResponse {
  as_of: string;
  items: RentItemView[];
  annual_rent: string;
  annual_net_rent: string;
  total_return_with_rent_pct: string | null;
  gross_yield: string | null;
  yield_on_cost: string | null;
  net_yield: string | null;
}

export interface PastPropertyView {
  id: string;
  name: string;
  share_pct: string;
  sold_on: string | null;
  proceeds: string | null;
  invested: string;
  realised_gain: string | null;
}

export interface RealEstatePastResponse { as_of: string; scope: string; properties: PastPropertyView[] }

export interface QuickCaptureIn {
  type: PropertyType;
  city: string;
  area_sqft?: string | null;
  value?: string | null;
  member_id?: string | null;
}

export interface PinInfo {
  offices: { office_name: string; office_type: string }[];
  district: string;
  state_code: string;
  index_geo_code: string | null;
  sources: { name: string; url: string; attribution: string }[];
}

export interface StampDutyEstimate {
  base_value: string;
  duty_pct: string;
  cess_pct: string;
  stamp_duty: string;
  registration_pct: string;
  registration_cap: string | null;
  registration: string;
  total: string;
  effective_from: string;
  source_notification_url: string | null;
  note: string;
}

// Presentation fixture only; no endpoint returns this card.
export interface ReferenceCard {
  label: string;
  disclaimer: string;
  rate: string;
  unit: string;
  area_basis: string;
  reference_value: string;
  difference_pct: string;
  source_url: string;
  source_note: string;
  zone_ref: string | null;
  categories: string[];
}

// Presentation fixture only; reminders use the existing notification system.
export interface PropertyReminderReference {
  property_name: string;
  value_used: string;
  typed_value: string;
  net_value: string;
  source_label: string;
  message: string;
  family_limit: string;
  property_value: string;
  loan_balance: string;
  sgb_maturity: string;
  early_redemption_enabled: boolean;
  privacy_note: string;
}

export interface LoanPatch {
  amount?: string;
  emi?: string;
  rate?: string;
  months?: number;
  first_emi_date?: string;
  lender?: string;
  borrower_share_pct?: string;
  outstanding?: string;
  as_on?: string;
  source?: "manual" | "certificate";
}
export interface ReadyReckonerIn {
  rate: string;
  unit: "sqft" | "sqm" | "sqyd" | "acre" | "guntha";
  area_basis?: "carpet" | "built_up" | "super_built_up" | "plot" | null;
  zone?: string | null;
}
export interface ReadyReckonerUseIn { value: string; on: string }
export interface ReadyReckonerResponse {
  rr_source: "delhi_circle_rates" | "typed" | null;
  label: string;
  disclaimer: string;
  rate: string | null;
  unit: string | null;
  area_basis: string | null;
  reference_value: string | null;
  difference_pct: string | null;
  value: string | null;
  difference_percent: string | null;
  source_url: string | null;
  source_note: string | null;
  zone_ref: string | null;
  categories: string[];
  // Additive; absent in older payloads.
  area_sqft?: string | null;
  area_sqm?: string | null;
  year?: number | null;
  zone_label?: string | null;
  category?: string | null;
}
export interface PropertyRemindersResponse {
  property_name: string;
  value_used: string | null;
  typed_value: string | null;
  net_value: string | null;
  source_label: string | null;
  message: string | null;
  reminders: { kind: string; due: string; dates: string[]; message: string }[];
}
export interface ReminderPreference {
  kind: "sgb_maturity" | "asset_value_stale" | "rent_renewal" | "loan_balance_stale";
  in_app?: boolean | null;
  email?: boolean | null;
}
export interface ReminderSettingsIn { kinds: ReminderPreference[] }
export interface ReminderSettingsResponse extends ReminderSettingsIn {
  family_weekly_cap: number;
  family_limit: string;
  property_value: string;
  loan_balance: string;
  sgb_maturity: string;
  early_redemption_enabled: boolean;
  privacy_note: string;
}
