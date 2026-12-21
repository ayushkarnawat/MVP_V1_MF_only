export type XrayFundState = "ready" | "no_changes" | "one_month" | "holdings_not_available";
export type XrayChangeKind = "new" | "exited" | "increased" | "decreased" | "renamed" | "demerger";
export type XrayMode = "funds" | "exposure";
export interface XrayThresholds {
  change_pct: string;
  highlight_pct: string;
  highlight_sector_pct: string;
  exposure_pct: string;
}
export interface XrayChangeRow {
  key: string;
  isin: string | null;
  name: string;
  sector: string;
  previous: string | null;
  current: string | null;
  delta: string;
  kind: XrayChangeKind;
  highlighted: boolean;
  was_name: string | null;
  demerger_from: string | null;
  demerger_to: string[];
  effective: string | null;
}
export interface XrayMove { name: string; delta: string }
export interface XraySectorTable {
  months: [string, string, string, string];
  rows: {
    sector: string;
    weight_now: string;
    cells: [string | null, string | null, string | null, string | null];
    highlighted: [boolean, boolean, boolean, boolean];
    behind_move: { name: string; delta: string; kind: XrayChangeKind }[];
  }[];
}
export interface XrayTrends {
  steady: { sector: string; months: number; direction: "rose" | "fell"; from_weight: string; to_weight: string } | null;
  newest: { sector: string; from_weight: string; to_weight: string; top_stock: string | null } | null;
}
export interface XrayFund {
  rank: number;
  scheme_id: string;
  name: string;
  category: string;
  amc_name: string;
  value: string;
  share_pct: string;
  state: XrayFundState;
  reason: string | null;
  published_on: string | null;
  current_month: string | null;
  previous_month: string | null;
  next_month_label: string | null;
  counts: { new: number; exited: number; moved: number };
  sector_strip: { sector: string; delta: string | null }[];
  summary: { added: number; exited: number; biggest_increase: XrayMove | null; same_count: number; small_moves: XrayMove[] };
  rows: XrayChangeRow[];
  unchanged_count: number;
  total_holdings: number;
  bars: XrayChangeRow[];
  sector_table: XraySectorTable;
  trends: XrayTrends;
  exposure_banner: { stock: string; direction: "rose" | "fell"; before: string; after: string; value: string; fund_name: string; weight: string } | null;
}
export interface XrayExposureRow {
  name: string;
  isin: string | null;
  sector: string;
  before: string;
  after: string;
  delta: string;
  caused_by: { fund_name: string; flag: "new" | "exited" | null }[];
}
export interface XrayHeroData {
  changes_total: number;
  funds_ready: number;
  sector_up: { sector: string; delta: string } | null;
  sector_down: { sector: string; delta: string } | null;
  chips: XrayExposureRow[];
}
export interface XrayByFund {
  scheme_id: string;
  name: string;
  value: string;
  top_three: { name: string; weight: string }[];
  holdings_count: number;
  this_month: `changes:${number}` | "no_changes" | "debt_fund" | "not_in_top3" | "not_available" | "one_month";
}
export interface FundXray {
  scope: "aggregate" | "member";
  member_id: string | null;
  member_name: string | null;
  computed_at: string;
  data_as_of: string | null;
  pair: { previous_month: string | null; current_month: string | null };
  thresholds: XrayThresholds;
  funds: XrayFund[];
  skipped_debt: { scheme_id: string; name: string; value: string; rank: number } | null;
  hero: XrayHeroData;
  exposure: { rows: XrayExposureRow[]; count: number; threshold: string };
  by_fund: XrayByFund[];
}
