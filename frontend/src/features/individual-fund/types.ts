// Contract types for the Individual Fund page API (GET /fund-page/{scheme_id}/...).
// Source: Docs/orchestration/ui-redesign-IB-individual-fund-backend-handoff.md, Appendix A.1.
// FIXTURE STATUS (IF-C): the Individual Fund backend is built and merged. The JSON files in ./fixtures are
// byte-identical copies of backend/tests/fixtures/fund/*.json, except summary_not_held.json, copied from
// backend/tests/golden/fund_page/summary_not_held.json. The original member-scoped not-held fixture is preserved
// as summary_other_member.json. fixtures/fixtures.test.ts guards the fixtures against these types.
// These types and the fixtures are orchestrator-owned: never edit them.
//
// Conventions: every ready body has status "ready"; an unavailable body is exactly
// { status: "unavailable", reason } (HTTP 200). Money, units, NAV and percent values are strings. Percent
// values are percent numbers ("18.2000" is 18.2 percent) except `xirr` fields, which are fractions
// ("0.185300" is 18.53 percent), exactly as the Dashboard serialises them. Dates are ISO text.

export type Tone = "pos" | "warn" | "neg" | "info" | "neu";

/** A scope is the word "combined" or a household member id. */
export type FundScope = string;

export interface Unavailable {
  status: "unavailable";
  reason: string;
}

export type PerformancePeriod = "1M" | "3M" | "6M" | "1Y" | "3Y" | "5Y" | "All";
export type FundPageMode = "portfolio" | "explore";
export type ReturnsMode = "inception" | "current";
export type RollingWindow = 1 | 3 | 5;
export type PeriodReturnsPeriod = "1M" | "3M" | "6M" | "1Y" | "3Y" | "5Y" | "All";

export interface SeriesPoint {
  date: string;
  pct: string;
}

// ---- 1. summary ----------------------------------------------------------------------------------------

export interface SchemeInfo {
  id: string;
  name: string;
  plan: string;
  category: string;
  amc_name: string;
}

export interface MemberRef {
  id: string;
  name: string;
}

export interface FolioInfo {
  folio_id: string;
  member_id: string;
  member_name: string;
  folio_masked: string;
  /** Batch C 17c: the full folio number as first printed. Screens show this (through FolioNumber). */
  folio_number: string;
}

export interface ExpenseRatio {
  value: string;
  reference_period: string;
  plan: string;
}

export interface SummaryTiles {
  current_value: string | null;
  share_of_portfolio_pct: string | null;
  invested: string | null;
  total_gain: string | null;
  total_gain_pct: string | null;
  xirr: string | null;
  expense_ratio: ExpenseRatio | null;
}

export interface SummaryDetails {
  units: string | null;
  average_nav: string | null;
  current_nav: string | null;
  invested: string | null;
  current_value: string | null;
  gain: string | null;
  gain_pct: string | null;
  xirr: string | null;
  first_investment: string | null;
  last_investment: string | null;
  opening_lot: { units: string; since: string; cost_source: "cas_cost" | "nav_on_start" | "manual" } | null;
  folios: FolioInfo[];
}

// One entry per live scheme of the same fund family (H1-12); `plan` is null when the stored plan is unknown.
export interface FundVariant {
  scheme_id: string;
  plan: "direct" | "regular" | null;
  option: "growth" | "idcw_payout" | "idcw_reinvest" | "bonus" | "other";
  held: boolean;
}

export interface SummaryResponse {
  status: "ready";
  scope: string;
  held: boolean;
  held_by_other_members: MemberRef[];
  nav_as_of: string;
  nav_stale: boolean;
  has_history: boolean;
  variants?: FundVariant[];
  scheme: SchemeInfo;
  tiles: SummaryTiles;
  details: SummaryDetails;
}

// ---- 2. folio number -----------------------------------------------------------------------------------

export interface FolioNumberResponse {
  status: "ready";
  folio_id: string;
  folio_number: string;
}

// ---- 3. performance ------------------------------------------------------------------------------------

export interface BenchmarkDetails {
  benchmark_source?: "factsheet" | "closest" | "category" | "none" | null;
  declared_benchmark_name?: string | null;
  benchmark_note?: string | null;
}
export interface PerformanceResponse extends BenchmarkDetails {
  status: "ready";
  scheme_id: string;
  period: PerformancePeriod;
  start: string;
  end: string;
  clamped: boolean;
  since_launch: boolean;
  fund: SeriesPoint[];
  benchmark_index: string | null;
  benchmark_label: string | null;
  benchmark: SeriesPoint[] | null;
  benchmark_reason: string | null;
  period_returns: { fund: string | null; benchmark: string | null };
}

export interface PeerMedianOut {
  label: string;
  fund_count: number;
  state: "ok" | "small" | "hidden";
  points: SeriesPoint[];
  hidden_reason: string | null;
}

// Keep the original golden contract intact; old equity fixtures predate peer_median.
export interface PerformanceWireResponse extends PerformanceResponse {
  peer_median?: PeerMedianOut | null;
}

export interface DebtPerformanceResponse extends PerformanceWireResponse {
  peer_median: PeerMedianOut | null;
}

// ---- 4. returns ----------------------------------------------------------------------------------------

export type InceptionColumn = "1M" | "3M" | "6M" | "1Y" | "3Y" | "5Y" | "since_inception";
export type CurrentColumn = "1Y" | "3Y" | "5Y" | "since_first_investment";
export type InceptionCells = Record<InceptionColumn, string | null>;
export type CurrentCells = Record<CurrentColumn, string | null>;

export interface InceptionReturnsResponse extends BenchmarkDetails {
  printed_as_of?: string | null;
  status: "ready";
  mode: "inception";
  columns: InceptionColumn[];
  rows: { fund: InceptionCells; benchmark: InceptionCells | null };
  benchmark_reason: string | null;
  /** Additive (register C124, pending on the backend): the benchmark's name, e.g. "Nifty 500 TRI". Absent means the page says "Benchmark". */
  benchmark_label?: string | null;
}

export interface CurrentReturnsResponse extends BenchmarkDetails {
  printed_as_of?: string | null;
  status: "ready";
  mode: "current";
  columns: CurrentColumn[];
  rows: { holding_xirr: CurrentCells; benchmark_same_flows: CurrentCells | null };
  benchmark_reason: string | null;
  /** Additive (register C124, pending on the backend); see InceptionReturnsResponse. */
  benchmark_label?: string | null;
}

export type ReturnsResponse = InceptionReturnsResponse | CurrentReturnsResponse;

// ---- 5. risk -------------------------------------------------------------------------------------------

export interface RiskMetric {
  value: string | null;
  band: string | null;
  tone: Tone | null;
}

export interface RiskResponse {
  status: "ready";
  scheme_id: string;
  window_start: string;
  window_end: string;
  points: number;
  life_window: boolean;
  risk_free_rate: string;
  volatility: RiskMetric;
  max_drawdown: RiskMetric;
  sharpe: RiskMetric;
  beta: RiskMetric;
  beta_reason: string | null;
}

export interface RiskWireResponse extends RiskResponse {
  risk_free_source?: "series" | "fallback";
  risk_free_label?: string;
  // Pending Task 4: the current committed risk samples do not have this field.
  sharpe: RiskMetric & { hidden_reason?: string | null };
}

export interface DebtRiskResponse extends RiskWireResponse {
  debt_type?: string | null;
  risk_free_source: "series" | "fallback";
  risk_free_label: string;
}

// ---- 6 and 7. composition and all holdings ----------------------------------------------------------------

export interface TopHolding {
  name: string;
  isin: string;
  sector: string;
  weight: string;
}

export interface AllocationSlice {
  label: string;
  pct: string;
}

export interface AssetTypeSlice {
  key: string;
  label: string;
  pct: string;
}

export interface DebtProfileOut {
  // PROVISIONAL: backend P2 Task 2 must supply the classified debt type.
  debt_type?: { key: string; label: string } | null;
  ytm: string | null;
  modified_duration: string | null;
  macaulay_duration: string | null;
  average_maturity: string | null;
  prc_rate_class: number | null;
  prc_credit_class: number | null;
  riskometer: number | null;
  basis: Record<string, "file_footer" | "factsheet" | "computed" | null>;
  as_of: Record<string, string | null>;
}

export interface AllocationRowOut {
  key: string;
  label: string;
  percentage: string;
}

export interface DebtBondRowOut {
  instrument_name: string;
  rating: string | null;
  rating_bucket: string | null;
  instrument_kind: string | null;
  ytm: string | null;
  maturity_date: string | null;
  percentage: string;
}

export interface StateNoteOut {
  card: string;
  reason: string;
  sentence: string;
}

export interface CompositionResponse {
  status: "ready";
  scheme_id: string;
  holdings_as_of: string;
  age_tag: string | null;
  stock_count: number;
  top10: TopHolding[];
  allocation: { market_cap: AllocationSlice[]; sector: AllocationSlice[]; asset_type: AssetTypeSlice[] };
  unclassified_pct: string;
  // Additive fields can be absent in the original equity wire samples.
  kind?: "equity" | "debt" | "hybrid";
  debt_profile?: DebtProfileOut | null;
  allocation_rating?: AllocationRowOut[];
  allocation_instrument?: AllocationRowOut[];
  allocation_maturity?: AllocationRowOut[];
  bond_top10?: DebtBondRowOut[];
  state_notes?: StateNoteOut[];
}

export interface HoldingRowOut {
  name: string;
  /** Null for a holding that has no ISIN (a government bond line, the cash line). */
  isin: string | null;
  sector: string;
  asset_type: string;
  weight: string;
}

export interface HoldingsListResponse {
  status: "ready";
  scheme_id: string;
  holdings_as_of: string;
  age_tag: string | null;
  count: number;
  rows: HoldingRowOut[];
}

// ---- 8. manager ----------------------------------------------------------------------------------------

export interface ManagerOut {
  name: string;
  role: string;
  managing_since: string;
  tenure_years: string;
}

export interface ManagerResponse {
  status: "ready";
  scheme_id: string;
  reference_period: string;
  details_available: boolean;
  managers: ManagerOut[];
}

// ---- 9. score ------------------------------------------------------------------------------------------

export interface ScoreResponse {
  status: "ready";
  source: "stored" | "computed";
  computed_at: string;
  scheme_id: string;
  scheme_name: string;
  category_unavailable: boolean;
  insufficient_history: boolean;
  thin_category: boolean;
  risk_adjusted_tier: number | null;
  cost_adjustment: string | null;
  final_score: string | null;
  return_percentile: string | null;
  risk_percentile: string | null;
  consistency_hit_rate: string | null;
  scheme_return: string | null;
  category_avg_return: string | null;
  downside_deviation: string | null;
  category_avg_downside_deviation: string | null;
  consistency_hits: number | null;
  consistency_total_windows: number | null;
}

// ---- 10 to 14. peers (tier 3) ----------------------------------------------------------------------------

export interface CategorySeriesResponse {
  status: "ready";
  period: PerformancePeriod;
  granularity: "daily" | "month_end";
  category: string;
  peers_used: number;
  peers_total: number;
  thin_category: boolean;
  points: SeriesPoint[];
}

export interface CategoryReturnsResponse {
  status: "ready";
  columns: InceptionColumn[];
  category: InceptionCells;
  peers_used: Record<InceptionColumn, number>;
  thin_category: boolean;
}

export interface RollingPoint {
  date: string;
  fund: string | null;
  benchmark: string | null;
  category: string | null;
}

export interface RollingResponse {
  status: "ready";
  window_years: RollingWindow;
  points: RollingPoint[];
}

export interface PeriodBucket {
  label: string;
  start: string;
  end: string;
  fund: string | null;
  benchmark: string | null;
  category: string | null;
}

export interface PeriodReturnsResponse {
  status: "ready";
  period: PeriodReturnsPeriod;
  bucket: "week" | "month" | "quarter" | "year";
  buckets: PeriodBucket[];
}

export interface ScatterPointOut {
  scheme_id: string;
  name: string;
  return_pct: string;
  volatility_pct: string;
  is_fund: boolean;
  /** Additive (register C124, pending on the backend): true when the household holds this peer, so its dot can link to its fund page. Absent means "not known, do not link". */
  held?: boolean;
}

export interface ScatterResponse {
  status: "ready";
  window_start: string;
  window_end: string;
  thin_category: boolean;
  peer_volatility_median: string | null;
  points: ScatterPointOut[];
}

// ---- 15. insights --------------------------------------------------------------------------------------

export interface EvidenceItem {
  label: string;
  value: string;
}

export interface Fact {
  id: string;
  list: "key" | "strength" | "consideration";
  tone: Tone;
  text: string;
  evidence: EvidenceItem[];
  priority: number;
}

export interface InsightsResponse {
  status: "ready";
  key: Fact[];
  strengths: Fact[];
  considerations: Fact[];
  top_three: Fact[];
}

// ---- 16 and 17. overlap (the Overlap tab, packet IF-D; typed here so the golden overlap fixtures are guarded) ----------

export interface OverlapFundRef {
  scheme_id: string;
  scheme_name: string;
}

export interface OverlapDistribution {
  unique_to_fund_count: number;
  common_count: number;
  unique_to_others_count: number;
  unique_to_fund_pct: string;
  common_pct: string;
  unique_to_others_pct: string;
}

export interface OverlapCommonHolding {
  isin: string;
  name: string;
  sector: string;
  fund_weight: string;
  portfolio_weight: string;
  held_in_funds: OverlapFundRef[];
}

export interface OverlapSectorStock {
  isin: string;
  name: string;
  weight: string;
}

export interface OverlapSector {
  sector: string;
  pct: string;
  stocks: OverlapSectorStock[];
}

export interface OverlapTopFund extends OverlapFundRef {
  overlap_pct: string;
  common_stock_count: number;
}

export interface OverlapResponse {
  status: "ready";
  scheme_id: string;
  holdings_as_of: string;
  overlap_pct: string;
  common_stock_count: number;
  total_stock_count: number;
  distribution: OverlapDistribution;
  common_holdings: OverlapCommonHolding[];
  by_sector: OverlapSector[];
  top_overlap_funds: OverlapTopFund[];
  coverage: { covered_value_pct: string; funds_without_disclosure: OverlapFundRef[] };
}

export interface CompareFund extends OverlapFundRef {
  holdings_as_of: string;
  current_value: string;
}

export interface ImpactAmount {
  amount: string;
  pct: string;
}

export interface CompareCommonHolding {
  isin: string;
  name: string;
  sector: string;
  weight_a: string;
  weight_b: string;
  combined: string;
}

export interface CompareUniqueHolding {
  isin: string;
  name: string;
  sector: string;
  weight: string;
}

export interface CompareMarketCap {
  large: string;
  mid: string;
  small: string;
  other: string;
}

export interface OverlapCompareResponse {
  status: "ready";
  fund_a: CompareFund;
  fund_b: CompareFund;
  overlap_pct: string;
  counts: { unique_a: number; common: number; unique_b: number };
  impact: { common_both: ImpactAmount; unique_a: ImpactAmount; unique_b: ImpactAmount; other_funds: ImpactAmount };
  sector_comparison: { sector: string; common: string; a: string; b: string }[];
  common_holdings: CompareCommonHolding[];
  unique_holdings: { a: CompareUniqueHolding[]; b: CompareUniqueHolding[] };
  market_cap: { a: CompareMarketCap; b: CompareMarketCap };
}
