import type { FundScoresPayload } from "../fund-scores/types";

export interface AllocationBucket {
  label: string;
  current_value: string;
  percentage: string;
}

export interface AnalyticsAllocationSummary {
  by_category: AllocationBucket[];
  by_amc: AllocationBucket[];
  total_value: string;
}

export interface MemberStatus {
  id: string;
  name: string;
  has_data: boolean;
}

export interface AggregateAnalyticsAllocationResponse {
  members: MemberStatus[];
  allocation: AnalyticsAllocationSummary;
}

export interface FundTerRow {
  scheme_id: string;
  scheme_name: string;
  plan_type: string | null;
  ter: string | null;
  value: string;
  cost_1y: string | null;
  cost_3y: string | null;
  cost_5y: string | null;
}

export interface WeightedTerSummary {
  weighted_ter: string | null;
  covered_value: string;
  total_value: string;
  reference_period: string | null;
  uncovered_schemes: string[];
  cost_1y?: string | null;
  cost_3y?: string | null;
  cost_5y?: string | null;
  funds?: FundTerRow[];
}

export interface DirectRegularTerComparison {
  direct: WeightedTerSummary;
  regular: WeightedTerSummary;
}

export interface AggregateWeightedTerResponse {
  members: MemberStatus[];
  ter: WeightedTerSummary;
}

export interface AggregateDirectRegularTerResponse {
  members: MemberStatus[];
  ter: DirectRegularTerComparison;
}

export interface PeriodReturn {
  fund_return: string | null;
  category_avg: string | null;
  peers: number;
  weighting?: "fund_size" | "equal" | null;
  funds_without_size?: number;
}

export interface CategoryRankRow {
  scheme_id: string;
  scheme_name: string;
  sebi_category: string | null;
  category_unavailable: boolean;
  insufficient_history: boolean;
  scheme_return?: string | null;
  category_rank?: number | null;
  category_size?: number;
  percentile?: string | null;
  category_avg_return: string | null;
  thin_category: boolean;
  periods?: Partial<Record<"1y" | "3y" | "5y", PeriodReturn>>;
  plan_type?: string | null;
  category_avg_weighting?: "fund_size" | "equal" | null;
  category_avg_funds_without_size?: number;
}

export interface CategoryRankingSummary {
  funds: CategoryRankRow[];
}

export interface AggregateCategoryRankingResponse {
  members: MemberStatus[];
  ranking: CategoryRankingSummary;
}

/* Phase 2: Scorer Types (FR-5/FR-6/FR-7) */
export interface FundScoreRow {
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
  // Optional (not just nullable): a score row cached before this field
  // existed has these keys absent from the payload entirely, not null.
  scheme_return?: string | null;
  category_avg_return?: string | null;
  downside_deviation?: string | null;
  category_avg_downside_deviation?: string | null;
  consistency_hits?: number | null;
  consistency_total_windows?: number | null;
}

export interface PortfolioScoreSummary {
  funds: FundScoreRow[];
  weighted_score: string | null;
  covered_value: string;
  total_value: string;
  uncovered_schemes: string[];
}

export interface AggregatePortfolioScoreResponse {
  members: MemberStatus[];
  score: PortfolioScoreSummary;
}

/* Phase 2: Benchmark Comparison Types (FR-8/FR-9) */
export type BenchmarkIndex =
  | "nifty_50"
  | "nifty_500"
  | "nifty_largemidcap_250"
  | "nifty_midcap_150";

export interface IndexXirrRow {
  index: BenchmarkIndex;
  xirr: string | null;
}

export interface PortfolioBenchmarkSummary {
  portfolio_xirr: string | null;
  benchmarks: IndexXirrRow[];
}

export interface AggregatePortfolioBenchmarkResponse {
  members: MemberStatus[];
  benchmark: PortfolioBenchmarkSummary;
}

export interface FundBenchmarkRow {
  scheme_id: string;
  scheme_name: string;
  benchmark_index: BenchmarkIndex;
  fund_xirr: string | null;
  benchmark_xirr: string | null;
}

export interface FundVsBenchmarkSummary {
  funds: FundBenchmarkRow[];
  overall_portfolio_xirr: string | null;
  overall_broad_market_xirr: string | null;
}

export interface AggregateFundVsBenchmarkResponse {
  members: MemberStatus[];
  comparison: FundVsBenchmarkSummary;
}

export interface AnalyticsExportPayload {
  fund_scores?: FundScoresPayload | null;
  scopeName: string;
  allocation: AnalyticsAllocationSummary | null;
  ter: WeightedTerSummary | null;
  terComparison: DirectRegularTerComparison | null;
  ranking: CategoryRankingSummary | null;
  // Optional: exports saved before attribute 09 have no fund ranking.
  fundRanking?: FundRankingSummary | null;
  // Optional: exports saved before attribute 04 have no fund managers.
  fundManager?: FundManagerAllocationSummary | null;
  scoreSummary: PortfolioScoreSummary | null;
  portfolioBenchmark: PortfolioBenchmarkSummary | null;
  fundBenchmark: FundVsBenchmarkSummary | null;
  // Optional: exports saved before sub-project 2 have none of these. null = the section failed.
  assetAllocation?: AssetAllocationSummary | null;
  capAllocation?: CapAllocationSummary | null;
  stockHoldings?: StockHoldingsSummary | null;
  overlap?: OverlapSummary | null;
  valuation?: ValuationSummary | null;
  investmentWithdrawal?: InvestmentWithdrawalResult | null;
}

/* Consolidated precompute contract (backend/app/services/analytics/schemas.py) */
export const ANALYTICS_SECTION_NAMES = [
  "allocation",
  "ter",
  "ter_direct_regular",
  "benchmark",
  "benchmark_funds",
  "category_ranking",
  "ranking",
  "score",
  "investment_withdrawal",
  "fund_manager",
  "stock_holdings",
  "cap_allocation",
  "asset_allocation",
  "overlap",
  "valuation",
] as const;

export type AnalyticsSectionName = (typeof ANALYTICS_SECTION_NAMES)[number];

export interface CoverageFund {
  scheme_id: string;
  scheme_name: string;
}

export interface LookthroughFundAge extends CoverageFund {
  holdings_as_of: string;
  cadence: string;
  age_tag: "older_than_60_days" | "on_cycle" | null;
}

export interface FundContribution extends LookthroughFundAge {
  fund_weight_pct: string;
  stock_weight_pct: string;
}

export interface LookthroughCoverage {
  covered_value_pct: string;
  not_published_yet: CoverageFund[];
  not_available_from_amc: CoverageFund[];
  missing_value_schemes: CoverageFund[];
  funds: LookthroughFundAge[];
}

export interface StockHoldingRow {
  isin: string | null;
  instrument_name: string;
  sector_raw: string | null;
  asset_type: "equity_domestic" | "equity_international" | "debt" | "gold_silver" | "reit_invit" | "cash_equivalent" | "derivative" | "other";
  exposure_pct: string;
  exposure_value: string;
  contributing_funds: FundContribution[];
}

export interface StockHoldingsSummary {
  rows: StockHoldingRow[];
  nav_as_of: string | null;
  holdings_as_of: string | null;
  total_portfolio_value: string;
  coverage: LookthroughCoverage;
  truncated: boolean;
  total_stock_count: number;
  hide_headlines: boolean;
  excluded_share: string;
  non_equity_share: string;
}

export interface AggregateStockHoldingsResponse {
  members: MemberStatus[];
  stock_holdings: StockHoldingsSummary;
}

export interface CapAllocationBucket {
  key: "LARGE" | "MID" | "SMALL" | "OTHER";
  value: string;
  percentage_total: string;
  percentage_equity: string;
  rows: StockHoldingRow[];
  // rows is capped by the backend (largest first); value, percentages and this count cover every stock.
  row_count: number;
}

export interface CapAllocationSummary {
  buckets: CapAllocationBucket[];
  other: {
    non_equity_value: string;
    unclassified_equity_value: string;
    non_equity_rows: StockHoldingRow[];
    unclassified_equity_rows: StockHoldingRow[];
    non_equity_count: number;
    unclassified_equity_count: number;
  };
  total_portfolio_value: string;
  total_equity_value: string;
  nav_as_of: string | null;
  holdings_as_of: string | null;
  classification_as_of: string | null;
  coverage: LookthroughCoverage;
  hide_headlines: boolean;
  excluded_share: string;
}

export interface AggregateCapAllocationResponse {
  members: MemberStatus[];
  cap_allocation: CapAllocationSummary;
}

export interface AnalyticsSectionState {
  payload: Record<string, unknown> | null;
  computed_at: string | null;
  failed_at: string | null;
}

export interface AnalyticsScopeResponse {
  scope: string;
  recomputing: boolean;
  sections: Partial<Record<AnalyticsSectionName, AnalyticsSectionState>>;
}

export interface AnalyticsRetryResponse {
  dispatched: boolean;
}

export interface InvestmentWithdrawalEntry {
  transaction_id: string;
  date: string;
  type: string;
  amount: string;
  direction: "invested" | "withdrawn" | "reversal" | "switched_in" | "switched_out" | "opening";
  scheme_name: string;
  household_member_id: string;
  household_member_name: string;
}

export interface InvestmentWithdrawalBucket {
  period: string;
  invested: string;
  withdrawn: string;
  entries: InvestmentWithdrawalEntry[];
  switched_in?: string;
  switched_out?: string;
}

export interface InvestmentWithdrawalSipSummary {
  active_count: number;
  total_monthly_amount: string;
  missed_count: number;
}

export interface InvestmentWithdrawalResult {
  total_invested: string;
  total_withdrawn: string;
  net_invested: string;
  current_value: string;
  absolute_gain: string;
  monthly: InvestmentWithdrawalBucket[];
  yearly: InvestmentWithdrawalBucket[];
  sip_summary: InvestmentWithdrawalSipSummary;
  gifts_net: string; // value of gifts received minus given, at transfer value (ruling 9 Oct)
  total_switched_in?: string;
  total_switched_out?: string;
  switch_count?: number;
  opening_holdings?: string;
}


export interface FundRankingNeighbor {
  scheme_id: string;
  scheme_name: string;
  category_rank: number;
  composite_score: string;
}

export interface FundRankingComponent {
  percentile: string | null;
  raw: string | null;
}

export interface FundRankingComponents {
  return_3y: FundRankingComponent;
  return_5y: FundRankingComponent;
  category_relative: FundRankingComponent;
  low_volatility: FundRankingComponent;
  low_ter: FundRankingComponent;
}

export interface FundRankingRow {
  scheme_id: string;
  scheme_name: string;
  category_name: string | null;
  category_unavailable: boolean;
  insufficient_history: boolean;
  thin_category: boolean;
  too_few_peers: boolean;
  composite_score: string | null;
  category_rank: number | null;
  category_size: number;
  category_universe_size: number;
  percentile: string | null;
  return_1y: string | null;
  ranked_as: string | null;
  neighbors: FundRankingNeighbor[];
  components: FundRankingComponents;
  horizons?: Partial<Record<"1y" | "3y" | "5y", PeriodReturn>>;
  plan_type?: string | null;
}

export interface FundRankingSummary {
  funds: FundRankingRow[];
}

export interface AggregateFundRankingResponse {
  members: MemberStatus[];
  ranking: FundRankingSummary;
}

export interface ManagerFundRow {
  scheme_id: string;
  scheme_name: string;
  household_value: string;
  sequence_order: number;
  role: string | null;
}

export interface ManagerGroup {
  /** Absent on payloads stored before the main-manager rule (they split a fund equally). */
  main_source?: "marked" | "assumed";
  manager_name: string;
  amc_name?: string;
  percentage?: string;
  role: string | null;
  total_household_value: string;
  funds: ManagerFundRow[];
}

export interface UnavailableScheme {
  scheme_id: string;
  scheme_name: string;
  amc_name: string;
}

export interface FundManagerAllocationSummary {
  manager_groups: ManagerGroup[];
  unavailable_schemes: UnavailableScheme[];
  portfolio_value?: string;
  covered_value?: string;
  covered_percentage?: string;
}

export interface AggregateFundManagerAllocationResponse {
  members: MemberStatus[];
  fund_manager: FundManagerAllocationSummary;
}


export interface AssetAllocationClass {
  key: "equity" | "debt" | "gold" | "cash_like" | "real_estate" | "others";
  value: string;
  percentage: string;
}
export interface AssetAllocationVariant {
  classes: AssetAllocationClass[];
  equity_outer: { key: CapAllocationBucket["key"]; value: string; percentage: string }[];
  cap_allocation: CapAllocationSummary;
}
export interface AssetAllocationSummary {
  as_disclosed: AssetAllocationVariant;
  arbitrage_as_cash: AssetAllocationVariant;
  total_portfolio_value: string;
  covered_value: string;
  nav_as_of: string | null;
  holdings_as_of: string | null;
  coverage: LookthroughCoverage;
  hide_headlines: boolean;
  excluded_share: string;
  arbitrage_funds: CoverageFund[];
}
export interface AggregateAssetAllocationResponse {
  members: MemberStatus[];
  asset_allocation: AssetAllocationSummary;
}


export interface OverlapFund extends CoverageFund { current_value: string; }
export interface OverlapCommonStock {
  isin: string;
  instrument_name: string;
  weight_a: string;
  weight_b: string;
}
export interface OverlapPair {
  fund_a: OverlapFund;
  fund_b: OverlapFund;
  overlap_pct: string;
  common_stocks: OverlapCommonStock[];
  common_total: number;
}
export interface OverlapSummary {
  matrix_funds: OverlapFund[];
  matrix: OverlapPair[];
  pairs_above_low: OverlapPair[];
  matrix_truncated: boolean;
  total_fund_count: number;
  common_stock_limit: number;
  bands: { low: string; high: string };
  concentration: { stock_count: number; exposure_pct: string }[];
  total_stock_count: number;
  nav_as_of: string | null;
  holdings_as_of: string | null;
  total_portfolio_value: string;
  coverage: LookthroughCoverage;
  hide_headlines: boolean;
  excluded_share: string;
}
export interface AggregateOverlapResponse {
  members: MemberStatus[];
  overlap: OverlapSummary;
}


export interface ValuationMetric {
  ratio: string | null;
  coverage_pct: string;
  enough_data: boolean;
  fund_coverage_pct?: string;
  as_of_date: string | null;
  missing: { isin: string | null; instrument_name: string; exposure_value: string; percentage_equity: string; reason: string }[];
  unavailable_reason?: string | null;
}
export interface ValuationIndex {
  index_name: "nifty_50" | "nifty_500";
  pe_ratio: string | null;
  pb_ratio: string | null;
  pe_as_of: string | null;
  pb_as_of: string | null;
  pe_delta_pct: string | null;
  pb_delta_pct: string | null;
}
export interface ValuationSummary {
  pe: ValuationMetric;
  pb: ValuationMetric;
  indices: ValuationIndex[];
  total_equity_value: string;
  total_portfolio_value: string;
  nav_as_of: string | null;
  holdings_as_of: string | null;
  coverage: LookthroughCoverage;
  hide_headlines: boolean;
  excluded_share: string;
  footnotes: string[];
}
export interface AggregateValuationResponse {
  members: MemberStatus[];
  valuation: ValuationSummary;
}
