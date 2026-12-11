export type GoldType = "sgb" | "etf" | "fund" | "physical";

export interface GoldOwnerView {
  member_id: string;
  name: string;
  share_pct: string;
}

export interface GoldPriceView {
  price_per_g: string;
  as_of: string;
  method: string;
  label: string;
  low_confidence: boolean;
  stale_business_days: number;
  anchor_warning: boolean;
  label_blocked: boolean;
  inputs_count: number;
  spread_pct: string;
  description: string;
}

export interface GoldTiles {
  total_value: string | null;
  invested: string;
  profit_loss: string | null;
  xirr: string | null;
  gold_quantity: string | null;
  sgb_interest_received: string;
  share_of_tracked_wealth: string | null;
  next_sgb_maturity: string | null;
  excluded_count: number;
  excluded_value: string | null;
}

export interface GoldTypeSplit {
  gold_type: GoldType;
  value: string;
  share: string;
}

export interface GoldHoldingView {
  id: string;
  name: string;
  gold_type: GoldType;
  owners: GoldOwnerView[];
  quantity: string;
  fine_grams: string | null;
  invested: string | null;
  value: string | null;
  gain: string | null;
  return_pct: string | null;
  xirr: string | null;
  status: "current" | "stale" | "unavailable" | "past";
  as_of: string | null;
  source: string;
  cost_basis_kind: string;
  entry_precision: string;
  invested_label: string;
  return_label: string | null;
  chip: string | null;
}

export interface GoldDashboard {
  as_of: string;
  scope: string;
  status: "current" | "stale" | "unavailable";
  price: GoldPriceView | null;
  tiles: GoldTiles;
  type_split: GoldTypeSplit[];
  holdings: GoldHoldingView[];
  excluded_count: number;
  excluded_value: string | null;
  footnote: string | null;
}

export interface GoldScheduleRow {
  date: string;
  amount: string;
  source: string;
  received: boolean;
}

export interface GoldHoldingDetail {
  holding: GoldHoldingView;
  gross_weight_g: string | null;
  purity_code: string | null;
  purity_factor: string | null;
  honest_number: string | null;
  pledged: boolean;
  schedule: GoldScheduleRow[];
  early_exit_date: string | null;
  maturity_date: string | null;
}

export interface GoldPastResponse {
  as_of: string;
  scope: string;
  holdings: GoldHoldingView[];
}

export interface GoldReminder {
  kind: "sgb_maturity" | "sgb_early_exit" | "sgb_interest";
  date: string;
  message: string;
  opt_in_required: boolean;
}

export interface GoldRemindersResponse {
  holding_id: string;
  reminders: GoldReminder[];
}

export interface SgbSeriesView {
  id: string;
  name: string;
  isin: string;
  issue_date: string;
  issue_date_derived: boolean;
  issue_price: string;
  online_price: string | null;
  rate_pct: string;
  maturity_date: string;
  first_premature_date: string;
}

export interface SgbSeriesResponse { series: SgbSeriesView[] }

export interface GoldHoldingIn {
  gold_type: GoldType;
  name: string;
  member_id?: string | null;
  quantity?: string;
  acquired_on?: string;
  purchases?: GoldPurchaseIn[];
  amount_paid?: string | null;
  cost_basis_kind?: "purchase" | "estimated_from_rate" | "gift_or_inheritance" | "unknown";
  sgb_series_id?: string | null;
  scheme_id?: string | null;
  held_in?: "demat" | "rbi_retail_direct" | "bank" | "mf_folio" | "locker_home" | "bank_locker" | null;
  form?: "jewellery" | "coin" | "bar" | "mixed" | null;
  purity_code?: "24k" | "22k" | "18k" | "14k";
  making_charges?: string | null;
  bought_online_discount?: boolean;
}

export interface GoldHoldingPatch {
  name?: string;
  held_in?: NonNullable<GoldHoldingIn["held_in"]>;
  pledged?: boolean;
  joint_note?: string;
}

export interface GoldPriceOverrideIn {
  value: string;
  as_of: string;
  note?: string | null;
}

export interface GoldRatePoint {
  as_of: string;
  price_per_g: string;
  method: string;
  label: string;
  low_confidence: boolean;
  stale_business_days: number;
}

export interface GoldRatesResponse {
  metal: string;
  purity: string;
  rates: GoldRatePoint[];
}

export interface GoldErrorResponse { detail: string }

export interface GoldPurchaseIn { date: string; units: string; amount: string }
export interface GoldSchemeView {
  scheme_id: string;
  name: string;
  gram_factor: string | null;
  nav: string | null;
  nav_date: string | null;
}
export interface GoldSchemesResponse { schemes: GoldSchemeView[] }
export interface GoldQuickCaptureIn { member_id: string; grams: string }
export interface GoldRoughPrompt { asset_id: string; fine_grams: string; text: string }
export interface GoldRoughPromptsResponse { prompts: GoldRoughPrompt[] }
export interface GoldRoughRefineIn { member_id: string; fine_grams: string; part_of_rough: boolean }
export interface GoldLockerPieceIn {
  member_id: string;
  name: string;
  gross_weight_g: string;
  purity_code: "24k" | "22k" | "18k" | "14k";
  form: "jewellery" | "coin" | "bar";
  item_preset?: string | null;
  held_in?: "locker_home" | "bank_locker";
  acquired_on: string | null;
  acquired_on_precision: "day" | "month" | "year";
  cost_basis_kind: NonNullable<GoldHoldingIn["cost_basis_kind"]>;
  amount: string | null;
}
export interface GoldLockerIn { pieces: GoldLockerPieceIn[]; refinement?: Record<string, boolean> }
export interface GoldLockerResponse { holdings: GoldHoldingDetail[] }
