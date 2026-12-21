export interface FundClassSnapshot {
  asset_class: string | null;
  debt_type: string | null;
  source: string | null;
  tax_class: string | null;
}

export interface ClassChangedRow {
  scheme_id: string;
  name: string;
  heading: string | null;
  before: FundClassSnapshot;
  now: FundClassSnapshot;
  seen_on: string;
}

export interface ClassOverrideRow {
  id: number;
  scheme_id: string;
  name: string;
  value: string;
  effective_from: string;
  approved_by: string;
  reason: string | null;
}
