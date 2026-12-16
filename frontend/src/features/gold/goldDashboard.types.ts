export type GoldType = "sgb" | "etf" | "fund" | "physical";
export type GoldFilterType = "all" | GoldType;
export type GoldDashboardStatus = "loading" | "ready" | "empty" | "unavailable" | "error";

export interface GoldPrice {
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

export interface GoldTilesData {
  total_value: string | null;
  invested: string | null;
  profit_loss: string | null;
  xirr: string | null;
  gold_quantity: string | null;
  sgb_interest_received: string | null;
  share_of_tracked_wealth: string | null;
  next_sgb_maturity: string | null;
  excluded_count: number;
  excluded_value: string | null;
}

export interface GoldTypeSplit {
  gold_type: GoldType | string;
  value: string;
  share: string;
}

export interface GoldHoldingOwner {
  member_id: string;
  name: string;
  share_pct: string;
}

export interface GoldHolding {
  id: string;
  name: string;
  gold_type: GoldType | string;
  owners: GoldHoldingOwner[];
  quantity: string;
  fine_grams: string;
  invested: string | null;
  value: string | null;
  gain: string | null;
  return_pct: string | null;
  xirr: string | null;
  status: string;
  as_of: string;
  source: string;
  cost_basis_kind: string;
  entry_precision: string;
  invested_label: string;
  return_label: string | null;
  chip: string | null;
  making_charge_pct?: number | string | null;
  xirr_hint?: "needs_year" | null;
}

export interface GoldDashboardData {
  as_of: string;
  scope: string;
  status: string;
  price: GoldPrice | null;
  tiles: GoldTilesData;
  type_split: GoldTypeSplit[];
  holdings: GoldHolding[];
  excluded_count: number;
  excluded_value: string;
  footnote: string | null;
}
