export type GoldType = "sgb" | "etf" | "fund" | "physical";

export interface GoldMember {
  id: string;
  name: string;
}

export interface SeriesRow {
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

export interface EtfScheme {
  scheme_id: string;
  name: string;
  gram_factor: string;
  nav: string;
  nav_date: string;
}

export interface RoughPromptData {
  asset_id: string;
  fine_grams: string;
  text: string;
}

export interface GoldPurchaseRow {
  date: string;
  units: string;
  price: string;
  amount: string;
}

export interface GoldPurchaseTotals {
  units: string;
  average_price: string;
  amount: string;
}

export interface GoldHoldingOwner {
  member_id: string;
  name: string;
  share_pct: string;
}

export interface GoldHolding {
  id: string;
  name: string;
  gold_type: string;
  owners: GoldHoldingOwner[];
  quantity: string;
  fine_grams: string;
  invested: string;
  value: string;
  gain: string;
  return_pct: string;
  xirr: string | null;
  status: string;
  as_of: string;
  source: string;
  cost_basis_kind: string;
  entry_precision: string;
  invested_label?: string | null;
  return_label?: string | null;
  chip?: string | null;
}

export interface GoldHoldingResponse {
  holding: GoldHolding;
  gross_weight_g: string | null;
  purity_code: string | null;
  purity_factor: string | null;
  honest_number: string | null;
  pledged: boolean;
  schedule?: unknown[];
  early_exit_date?: string | null;
  maturity_date?: string | null;
}

export interface AddGoldValues {
  gold_type?: GoldType | string;
  member_id?: string;
  held_in?: string;
  sgb_series_id?: string;
  series?: SeriesRow;
  grams?: string;
  bought_online_discount?: boolean;
  purchase_price?: string;
  purchase_date?: string;
  scheme_id?: string;
  scheme?: EtfScheme;
  gram_factor?: string;
  units?: string;
  purchases?: GoldPurchaseRow[];
  totals?: GoldPurchaseTotals;
  cost_basis_kind?: string;
  [key: string]: unknown;
}
