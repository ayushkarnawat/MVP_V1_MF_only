// Provisional P4 contract; replace assumptions with route samples after the backend merge.
export type RateChangePP = "0.5" | "1" | "2" | "-1";

export type DebtScenarioType =
  | "overnight_liquid" | "money_market" | "short_term" | "medium_long"
  | "government" | "credit_risk" | "target_maturity" | "fixed_maturity" | "hybrid";

export type DebtScenarioBasis = "duration" | "assumption_no_duration";
export type CrisisDebtBasis = "own_nav" | "category_median";

export interface DebtScenarioRow {
  scheme_id: string;
  name: string;
  debt_type: DebtScenarioType | null;
  modified_duration: string | null;
  value: string;
  move_pct: string | null;
  move_rupees: string | null;
  basis: DebtScenarioBasis;
}

// Totals are supplied by the server; the client only formats these strings.
export interface DebtScenarioTotal {
  value: string;
  modified_duration: string | null;
  move_pct: string | null;
  move_rupees: string | null;
}

export interface CreditScenarioRow {
  rating_bucket: string;
  label: string;
  spread_pp: string;
  move_rupees: string | null;
  available?: boolean;
}

export interface DebtScenarioFields {
  debt_rows?: DebtScenarioRow[];
  debt_total?: DebtScenarioTotal | null;
  credit_rows?: CreditScenarioRow[];
  rate_change_pp?: string | null;
}

export interface CrisisDebtFields {
  basis?: CrisisDebtBasis | null;
  basis_label?: string | null;
}
