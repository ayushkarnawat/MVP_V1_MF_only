import { type Schema, arr, bool, either, lit, nullable, obj, optional, str } from "../individual-fund/fixtures/schema";
import type { SummaryResponse } from "../individual-fund/types";
import type { NotScoredReason as QaNotScoredReason } from "@/types/qaFixes";

export type { SummaryResponse } from "../individual-fund/types";
export type OptionKind = "growth" | "idcw_payout" | "idcw_reinvest" | "bonus" | "other";
export interface FundRow {
  scheme_id: string; name: string; amc_name: string; category: string;
  plan: "direct" | "regular" | null; option: OptionKind | null; held: boolean;
  nav: string | null; nav_date: string | null; data_flags: string[];
}
export interface NameGroup { name: string; fund_count: number }
export interface StockGroup extends NameGroup { isin: string }
export interface SearchResult {
  your_funds: FundRow[]; all_funds: FundRow[]; fund_houses: NameGroup[];
  managers: NameGroup[]; stocks: StockGroup[]; total_matches: number;
  hint: "type_more" | null; as_of: string | null; computed_at: string;
}
export interface HomeFacts {
  fund_houses: number; categories: number; latest_price_date: string | null;
  as_of: string; computed_at: string;
}
export interface HomeCategoryShare { label: string; share_pct: string }
export interface HomePortfolioReady {
  status: "ready";
  scope_label: string;
  funds_held: number;
  categories: number;
  largest_category: HomeCategoryShare | null;
  allocation: HomeCategoryShare[];
  not_held_categories: string[];
  as_of: string | null;
  computed_at: string;
}
export interface HomePortfolioPending {
  status: "no_portfolio" | "not_ready";
  scope_label: string;
  computed_at: string;
}
export type HomePortfolio = HomePortfolioReady | HomePortfolioPending;
export interface HeldVia { scheme_id: string; scheme_name: string }
export interface SharedStock {
  isin: string; name: string; weight_in_fund: string; weight_in_portfolio: string;
  shared: string; held_via: HeldVia[];
}
export type FitCaveat = "disclosure_may_be_weeks_old" | "overlap_not_good_or_bad" | "portfolio_list_truncated";
export interface FitResult {
  overlap_pct: string; basis: string; shared_stocks: SharedStock[]; as_of: string;
  computed_at: string; caveats: FitCaveat[]; partial: boolean;
  portfolio_stocks_counted: number; portfolio_stocks_total: number;
}
export interface FitUnavailable {
  status: "unavailable";
  reason: "consent_required" | "no_portfolio" | "no_lookthrough" | "no_disclosure";
  as_of: string | null; computed_at: string;
}
export interface FitConsent {
  document_type: "explore_portfolio_fit"; document_version: string; content: string; accepted: boolean;
}
export interface NotComputed { status: "unavailable"; reason: "not_computed_yet" }
/** Whether a fund has enough stored prices for return, risk and rank figures (backend history_status.py).
 * Optional on the wire: an older backend does not send it, and a list row with enough history leaves it out. */
export interface HistoryStatus { sufficient: boolean; nav_days: number; since: string | null }
export interface OverviewResult {
  scheme_id: string; as_of: string; computed_at: string;
  glance: OverviewGlance;
  facts: {
    nav: string | null; nav_date: string | null; size: string | null; size_date?: string | null; cost: string | null;
    return_3y_pct: string | null; low_52_week: string | null; high_52_week: string | null;
    first_price_date: string | null;
  };
  report_card: ReportCard | ReportUnavailable; what_changed: WhatChanged | ReportUnavailable;
  numbers_with_context: NumbersWithContext | ReportUnavailable;
  history_status?: HistoryStatus;
}
export interface SeriesPoint { date: string; value: string | null; data_flags: ("stale")[] }
export interface CalcSeriesResult {
  scheme_id: string; as_of: string; computed_at: string; category: string; plan: string | null;
  first_price_date: string | null; longest_period_months: number; fund: SeriesPoint[];
  benchmark: SeriesPoint[] | null; category_average: SeriesPoint[] | null;
  category_average_reason: "not_available" | null;
}
/** Join the aligned comparison series by date before replay; absent prices stay null. */
export interface PricePoint {
  date: string; value: string | null; benchmarkValue?: string | null; categoryValue?: string | null;
}
export interface CalcInput {
  mode: "sip" | "lumpsum"; amount: string; startMonth: string; dayOfMonth: number;
  frequency: "monthly" | "quarterly"; stepUpPct?: string;
}
export interface GrowthPoint {
  date: string; invested: string; value: string; benchmarkValue: string | null; categoryValue: string | null;
}
export interface CalcResult {
  invested: string; value: string | null; gain: string | null;
  /** Annualised fraction, as with the existing fund-page XIRR. */
  xirrOrCagr: string | null;
  biggestFall: { pct: string; month: string | null; recoveredMonth: string | null };
  instalments: number; benchmarkValue: string | null; categoryValue: string | null;
  growthSeries: GrowthPoint[]; actualStartMonth: string | null; startAdjusted: boolean;
}

const matching = (pattern: RegExp): Schema<string> => ({ check: (value, path) =>
  typeof value === "string" && pattern.test(value) ? [] : [`${path}: invalid string`] });
const decimal = matching(/^-?\d+(?:\.\d+)?$/);
const date: Schema<string> = { check: (value, path) => {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return [`${path}: expected ISO date`];
  const parsed = Date.parse(`${value}T00:00:00Z`);
  return Number.isFinite(parsed) && new Date(parsed).toISOString().slice(0, 10) === value ? [] : [`${path}: invalid date`];
} };
const timestamp = matching(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/);
const uuid = matching(/^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i);
const money = nullable(decimal);
const count: Schema<number> = { check: (value, path) => typeof value === "number" && Number.isInteger(value) && value >= 0 ? [] : [`${path}: expected count`] };
const historyStatus = obj<HistoryStatus>({ sufficient: bool, nav_days: count, since: nullable(date) });
export const homeFactsSchema = obj<HomeFacts>({ fund_houses: count, categories: count,
  latest_price_date: nullable(date), as_of: date, computed_at: timestamp });
const fundRow = obj<FundRow>({ scheme_id: uuid, name: str, amc_name: str, category: str,
  plan: nullable(lit("direct", "regular")), option: nullable(lit("growth", "idcw_payout", "idcw_reinvest", "bonus", "other")),
  held: bool, nav: money, nav_date: nullable(date), data_flags: arr(str) });
const group = obj<NameGroup>({ name: str, fund_count: count });
export const searchSchema = obj<SearchResult>({ your_funds: arr(fundRow), all_funds: arr(fundRow), fund_houses: arr(group),
  managers: arr(group), stocks: arr(obj<StockGroup>({ name: str, fund_count: count, isin: str })),
  total_matches: count, hint: nullable(lit("type_more")), as_of: nullable(date), computed_at: timestamp });
const fitReady = obj<FitResult>({ overlap_pct: decimal, basis: str,
  shared_stocks: arr(obj<SharedStock>({ isin: str, name: str, weight_in_fund: decimal, weight_in_portfolio: decimal,
    shared: decimal, held_via: arr(obj<HeldVia>({ scheme_id: uuid, scheme_name: str })) })),
  as_of: date, computed_at: timestamp, caveats: arr(lit("disclosure_may_be_weeks_old", "overlap_not_good_or_bad", "portfolio_list_truncated")),
  partial: bool, portfolio_stocks_counted: count, portfolio_stocks_total: count });
export const fitSchema = either(fitReady, obj<FitUnavailable>({ status: lit("unavailable"),
  reason: lit("consent_required", "no_portfolio", "no_lookthrough", "no_disclosure"), as_of: nullable(date), computed_at: timestamp }));
export const fitConsentSchema = obj<FitConsent>({ document_type: lit("explore_portfolio_fit"), document_version: str, content: str, accepted: bool });
export const overviewSchema = obj<OverviewResult>({ scheme_id: uuid, as_of: date, computed_at: timestamp,
  glance: { check: (value, path) => glanceSchema.check(value, path) },
  facts: obj<OverviewResult["facts"]>({ nav: money, nav_date: nullable(date), size: money, size_date: optional(nullable(date)), cost: money,
    return_3y_pct: money, low_52_week: money, high_52_week: money, first_price_date: nullable(date) }),
  report_card: { check: (value, path) => either(reportCardSchema, reportUnavailableSchema).check(value, path) },
  what_changed: { check: (value, path) => either(whatChangedSchema, reportUnavailableSchema).check(value, path) },
  numbers_with_context: { check: (value, path) => either(numbersWithContextSchema, reportUnavailableSchema).check(value, path) },
  history_status: optional(historyStatus) });
const point = obj<SeriesPoint>({ date, value: money, data_flags: arr(lit("stale")) });
export const calcSeriesSchema = obj<CalcSeriesResult>({ scheme_id: uuid, as_of: date, computed_at: timestamp,
  category: str, plan: nullable(str), first_price_date: nullable(date), longest_period_months: count,
  fund: arr(point), benchmark: nullable(arr(point)), category_average: nullable(arr(point)), category_average_reason: nullable(lit("not_available")) });
export const summarySchema = obj<SummaryResponse>({ status: lit("ready"), scope: str, held: bool,
  held_by_other_members: arr(obj({ id: uuid, name: str })), nav_as_of: date, nav_stale: bool, has_history: bool,
  scheme: obj({ id: uuid, name: str, plan: str, category: str, amc_name: str }),
  tiles: obj({ current_value: money, share_of_portfolio_pct: money, invested: money, total_gain: money,
    total_gain_pct: money, xirr: money, expense_ratio: nullable(obj({ value: decimal, reference_period: str, plan: str })) }),
  details: obj({ units: money, average_nav: money, current_nav: money, invested: money, current_value: money,
    gain: money, gain_pct: money, xirr: money, first_investment: nullable(date), last_investment: nullable(date),
    opening_lot: nullable(obj({ units: decimal, since: date, cost_source: lit("cas_cost", "nav_on_start", "manual") })),
    folios: arr(obj({ folio_id: uuid, member_id: uuid, member_name: str, folio_masked: str, folio_number: str })) }),
  variants: optional(arr(obj({ scheme_id: str, plan: nullable(lit("direct", "regular")),
    option: lit("growth", "idcw_payout", "idcw_reinvest", "bonus", "other"), held: bool }))) });

export type ExplorePlan = "direct" | "regular";
export type ExploreMeasure = "ret_3y" | "ret_1y" | "ret_5y" | "risk_adjusted";
export interface ListQuery {
  plan?: ExplorePlan; sort?: string; dir?: "asc" | "desc";
  page?: number; size?: number; scope?: string;
  /** Category fund lists only: the backend rejects it on fund-house lists. Trimmed server-side, 2 to 60 characters. */
  q?: string;
}
export type RiskBand = "Low" | "Moderate" | "High";
export type RiskTone = "pos" | "warn" | "neg";
export type RankScope = "this_list" | "other_plan" | "not_ranked";
/** Another plan or option of the same fund, on a list row. */
export interface ListVariant {
  scheme_id: string; name: string; amc_name: string; plan: ExplorePlan | null; option: OptionKind;
  ret_1y: string | null; ret_3y: string | null; held: boolean; rank_scope: RankScope;
}
export interface ListFundRow {
  scheme_id: string; name: string; amc_name: string; category_key: string | null;
  plan_type: string | null; option_kind: OptionKind | null;
  nav: string | null; nav_date: string | null;
  ret_1y: string | null; ret_3y: string | null; ret_5y: string | null;
  aum: string | null; ter: string | null; sharpe_3y: string | null;
  rank: number | null; score: string | null; held: boolean;
  held_by_other_members: string[]; data_flags: string[];
  /** Additive list-row fields. The backend sends them on fund-list rows but not on a category's top_funds rows, so a row may lack them. */
  holdings_as_of?: string | null; risk_band?: RiskBand | null; risk_tone?: RiskTone | null; variants?: ListVariant[];
  /** Sent only for a fund with too little price history; such a row has no rank, score or long-period figures. */
  history_status?: HistoryStatus;
}
export interface ListEnvelope {
  as_of: string | null; computed_at: string | null; category: string | null;
  plan: ExplorePlan; stale: boolean;
}
export interface FundList extends ListEnvelope { rows: ListFundRow[]; total: number; page: number; size: number }
export interface CategoryExplainer {
  key: string; title: string; invests: string; drivers: string; risks: string;
  horizon: string; costs: string; body: string; version: number; reviewed_on: string;
}
export interface CategoryFundList extends FundList { explainer?: CategoryExplainer | null }
export interface ListSummary {
  key: string; name: string; fund_count: number; average_ret_3y: string | null;
  total_aum: string | null; data_flags: string[];
}
export interface AmcDirectory extends ListEnvelope { rows: ListSummary[] }
export interface CategorySummary extends ListSummary {
  held_count: number; group: string; criterion: ExploreMeasure; top_funds: ListFundRow[];
  notes: ("young_fund" | "index_fund")[];
}
export interface CategoryGroup { key: string; name: string; categories: string[] }
export interface CategoriesResult extends ListEnvelope {
  rows: CategorySummary[]; groups: CategoryGroup[]; unknown_categories: string[];
}
export interface WatchlistItem { scheme_id: string; added_at: string; alerts: boolean }
export interface WatchlistRow extends WatchlistItem {
  held: boolean; name: string; amc_name: string; category: string | null; plan: ExplorePlan | null;
  nav: string | null; nav_date: string | null; return_1y_pct: string | null;
  return_3y_pct: string | null; cost: string | null; what_changed: string[]; data_flags: string[];
}
export interface WatchlistResult { as_of: string; computed_at: string; rows: WatchlistRow[] }

const integer: Schema<number> = { check: (value, path) => typeof value === "number" && Number.isInteger(value) ? [] : [`${path}: expected integer`] };
const plan = lit<ExplorePlan>("direct", "regular");
const measure = lit<ExploreMeasure>("ret_3y", "ret_1y", "ret_5y", "risk_adjusted");
const listVariant = obj<ListVariant>({
  scheme_id: uuid, name: str, amc_name: str, plan: nullable(plan),
  option: lit<OptionKind>("growth", "idcw_payout", "idcw_reinvest", "bonus", "other"),
  ret_1y: money, ret_3y: money, held: bool, rank_scope: lit<RankScope>("this_list", "other_plan", "not_ranked"),
});
const listRow = obj<ListFundRow>({
  scheme_id: uuid, name: str, amc_name: str, category_key: nullable(str), plan_type: nullable(str),
  option_kind: nullable(lit<OptionKind>("growth", "idcw_payout", "idcw_reinvest", "bonus", "other")),
  nav: money, nav_date: nullable(date), ret_1y: money, ret_3y: money, ret_5y: money,
  aum: money, ter: money, sharpe_3y: money, rank: nullable(integer), score: money,
  held: bool, held_by_other_members: arr(str), data_flags: arr(str),
  holdings_as_of: optional(nullable(date)), risk_band: optional(nullable(lit<RiskBand>("Low", "Moderate", "High"))),
  risk_tone: optional(nullable(lit<RiskTone>("pos", "warn", "neg"))), variants: optional(arr(listVariant)),
  history_status: optional(historyStatus),
});
const envelope = { as_of: nullable(date), computed_at: nullable(timestamp), category: nullable(str), plan, stale: bool };
const fundList = { ...envelope, rows: arr(listRow), total: integer, page: integer, size: integer };
const explainer = obj<CategoryExplainer>({ key: str, title: str, invests: str, drivers: str, risks: str,
  horizon: str, costs: str, body: str, version: integer, reviewed_on: date });
const listSummary = { key: str, name: str, fund_count: integer, average_ret_3y: money, total_aum: money, data_flags: arr(str) };
export const categoryFundsSchema = obj<CategoryFundList>({ ...fundList, explainer: optional(nullable(explainer)) });
export const amcFundsSchema = obj<FundList>(fundList);
export const amcsSchema = obj<AmcDirectory>({ ...envelope, rows: arr(obj<ListSummary>(listSummary)) });
export const categoriesSchema = obj<CategoriesResult>({ ...envelope,
  rows: arr(obj<CategorySummary>({ ...listSummary, held_count: integer, group: str, criterion: measure, top_funds: arr(listRow), notes: arr(lit("young_fund", "index_fund")) })),
  groups: arr(obj<CategoryGroup>({ key: str, name: str, categories: arr(str) })), unknown_categories: arr(str),
});
export const watchlistSchema = obj<WatchlistResult>({ as_of: date, computed_at: timestamp,
  rows: arr(obj<WatchlistRow>({ scheme_id: uuid, added_at: timestamp, alerts: bool, held: bool, name: str, amc_name: str,
    category: nullable(str), plan: nullable(plan), nav: money, nav_date: nullable(date), return_1y_pct: money,
    return_3y_pct: money, cost: money, what_changed: arr(str), data_flags: arr(str) })),
});

export type ScreenerRisk = "low" | "moderate" | "high";
export interface ScreenerQuery {
  category?: string; amc?: string; plan?: ExplorePlan;
  cost_max?: string; size_min?: string; ret3y_min?: string; risk?: ScreenerRisk;
  history_min?: number; sort?: string; dir?: "asc" | "desc"; page?: number; size?: number; scope?: string;
}
export interface ScreenerResult extends FundList {
  hint: "loosen_filters" | "no_funds" | null; applied_filters: string[];
}
export interface PortfolioOverlap {
  status: "ok" | "unavailable"; overlap_pct: string | null; partial: boolean; caveats: string[]; reason: string | null;
}
export interface CompareFund extends ListFundRow {
  volatility_3y: string | null; max_drawdown_3y: string | null; beta_3y: string | null;
  history_days: number | null; holdings_as_of: string | null; portfolio_overlap: PortfolioOverlap;
  /** Percent points as a decimal string (e.g. "42.5" means 42.5%), null when no holdings disclosure. */
  top10_weight: string | null; manager_name: string | null; manager_since: string | null;
}
export interface PairOverlap {
  a: string; b: string; status: "ok" | "unavailable"; overlap_pct: string | null;
  common_stock_count: number | null; as_of: string | null;
  reason: "no_disclosure" | "no_stock_holdings" | null; missing: string[];
}
export interface CompareResult {
  as_of: string | null; computed_at: string | null; stale: boolean; max_funds: 3;
  rows: CompareFund[]; pair_overlaps: PairOverlap[];
}
export interface StockFundRow extends ListFundRow { weight: string; holdings_as_of: string }
export interface StockFundsResult {
  isin: string; stock_name: string | null; basis: "among funds with published holdings"; plan: ExplorePlan;
  rows: StockFundRow[]; total: number; page: number; size: number; as_of: string | null;
  computed_at: string; reason: "unknown_isin" | "no_published_holdings" | null;
}
export type ScenarioStatus = "ok" | "estimated" | "unavailable";
export interface ScenarioRow {
  scenario_id: string; name: string; scenario_type: string; start_date: string | null; end_date: string | null;
  is_ongoing: boolean; display_rank: number | null; status: ScenarioStatus; pct: string | null;
  is_proxied: boolean; proxy_basis: string | null; reason: "fund_not_existing" | "no_data" | null;
}
export interface ScenarioResult { scheme_id: string; rows: ScenarioRow[]; computed_at: string | null }

// Validate the shared row once, while keeping extensions strict without copying its fields.
// K names the extension's own fields plus any shared optional field the extension makes required
// (compare and stock rows always carry holdings_as_of), so that field is checked by the stricter schema.
function extendedListRow<T extends ListFundRow, K extends keyof T>(fields: { [P in K]-?: Schema<T[P]> }): Schema<T> {
  const extra = obj<Pick<T, K>>(fields);
  const keys = Object.keys(fields);
  return { check: (value, path) => {
    if (typeof value !== "object" || value === null || Array.isArray(value)) return listRow.check(value, path);
    const entries = Object.entries(value);
    return [
      ...listRow.check(Object.fromEntries(entries.filter(([key]) => !keys.includes(key))), path),
      ...extra.check(Object.fromEntries(entries.filter(([key]) => keys.includes(key))), path),
    ];
  } };
}
export const screenerSchema = obj<ScreenerResult>({ ...fundList,
  hint: nullable(lit("loosen_filters", "no_funds")), applied_filters: arr(str),
});
const portfolioOverlap = obj<PortfolioOverlap>({ status: lit("ok", "unavailable"), overlap_pct: money,
  partial: bool, caveats: arr(str), reason: nullable(str),
});
const compareFund = extendedListRow<CompareFund, Exclude<keyof CompareFund, keyof ListFundRow> | "holdings_as_of">({
  volatility_3y: money, max_drawdown_3y: money, beta_3y: money, history_days: nullable(integer),
  holdings_as_of: nullable(date), portfolio_overlap: portfolioOverlap,
  top10_weight: money, manager_name: nullable(str), manager_since: nullable(date),
});
export const compareSchema = obj<CompareResult>({ as_of: nullable(date), computed_at: nullable(timestamp), stale: bool,
  max_funds: lit<3>(3), rows: arr(compareFund), pair_overlaps: arr(obj<PairOverlap>({
    a: uuid, b: uuid, status: lit("ok", "unavailable"), overlap_pct: money, common_stock_count: nullable(integer),
    as_of: nullable(date), reason: nullable(lit("no_disclosure", "no_stock_holdings")), missing: arr(uuid),
  })),
});
export const stockFundsSchema = obj<StockFundsResult>({ isin: str, stock_name: nullable(str),
  basis: lit("among funds with published holdings"), plan,
  rows: arr(extendedListRow<StockFundRow, "weight" | "holdings_as_of">({ weight: decimal, holdings_as_of: date })),
  total: integer, page: integer, size: integer, as_of: nullable(date), computed_at: timestamp,
  reason: nullable(lit("unknown_isin", "no_published_holdings")),
});
export const scenariosSchema = obj<ScenarioResult>({ scheme_id: uuid, computed_at: nullable(timestamp),
  rows: arr(obj<ScenarioRow>({ scenario_id: uuid, name: str, scenario_type: str, start_date: nullable(date),
    end_date: nullable(date), is_ongoing: bool, display_rank: nullable(integer),
    status: lit<ScenarioStatus>("ok", "estimated", "unavailable"), pct: money,
    is_proxied: bool, proxy_basis: nullable(str), reason: nullable(lit("fund_not_existing", "no_data")),
  })),
});

export type SimilarFundsReason = "metrics_not_ready" | "no_similar";
/** Up to five funds of the same category and plan, most shared stock weight first. The order is the meaning: never re-sort. */
export interface SimilarFundsResult {
  scheme_id: string; rows: ListFundRow[]; as_of: string | null; computed_at: string | null; reason: SimilarFundsReason | null;
}
export const similarFundsSchema = obj<SimilarFundsResult>({ scheme_id: uuid, rows: arr(listRow), as_of: nullable(date),
  computed_at: nullable(timestamp), reason: nullable(lit<SimilarFundsReason>("metrics_not_ready", "no_similar")),
});

// Units: list-row aum and overview facts.size are rupees lakh (crore = value / 100).
// aum_flows money is rupees; returns, TER, volatility and weights are percent points.
// Expenses long-run figures are rupees. No conversion or formatting happens here.
// X4 research depth (H4-15)
export type RollingWindow = 12 | 36 | 60 | 84 | 120;
const researchNull: Schema<null> = { check: (value, path) => value === null ? [] : [`${path}: expected null`] };

export interface ExpenseUnavailable {
  status: "unavailable";
  reason: "no_ter_history";
}
export const expenseUnavailableSchema = obj<ExpenseUnavailable>({
  status: lit("unavailable"),
  reason: lit("no_ter_history"),
});

export interface TerPoint {
  month: string;
  ter: string;
}
export const terPointSchema = obj<TerPoint>({
  month: date,
  ter: decimal,
});

export interface PlanHistory {
  scheme_id: string;
  latest: string;
  latest_month: string;
  series: TerPoint[];
}
export const planHistorySchema = obj<PlanHistory>({
  scheme_id: uuid,
  latest: decimal,
  latest_month: date,
  series: arr(terPointSchema),
});

export interface CategoryExpense {
  plan: "direct" | "regular" | null;
  pool_size: number;
  median: string | null;
  gap_bps: string | null;
  reason: "metrics_not_ready" | "pool_under_minimum" | null;
}
export const categoryExpenseSchema = obj<CategoryExpense>({
  plan: nullable(lit("direct", "regular")),
  pool_size: integer,
  median: nullable(decimal),
  gap_bps: nullable(decimal),
  reason: nullable(lit("metrics_not_ready", "pool_under_minimum")),
});

export interface ExpenseChange {
  value: string | null;
  reason: "history_under_12_months" | null;
}
export const expenseChangeSchema = obj<ExpenseChange>({
  value: nullable(decimal),
  reason: nullable(lit("history_under_12_months")),
});

export interface LongRunLine {
  key: "this_fund" | "category_median" | "other_plan";
  plan: "direct" | "regular";
  ter: string;
  end_value: string;
}
export const longRunLineSchema = obj<LongRunLine>({
  key: lit("this_fund", "category_median", "other_plan"),
  plan: lit("direct", "regular"),
  ter: decimal,
  end_value: decimal,
});

export interface LongRun {
  principal: string;
  years: number;
  gross_return_pct: string;
  note: "illustration_not_forecast";
  lines: LongRunLine[];
}
export const longRunSchema = obj<LongRun>({
  principal: decimal,
  years: integer,
  gross_return_pct: decimal,
  note: lit("illustration_not_forecast"),
  lines: arr(longRunLineSchema),
});

export interface ExpenseHistory {
  status: "ready";
  scheme_id: string;
  plan: "direct" | "regular" | null;
  as_of: string;
  computed_at: string;
  direct: PlanHistory | null;
  regular: PlanHistory | null;
  history_from: string | null;
  history_months: number;
  category: CategoryExpense;
  change_12m: ExpenseChange;
  long_run: LongRun | null;
  long_run_reason: "plan_or_ter_unknown" | null;
}
export const expenseHistoryReadySchema = obj<ExpenseHistory>({
  status: lit("ready"),
  scheme_id: uuid,
  plan: nullable(lit("direct", "regular")),
  as_of: date,
  computed_at: timestamp,
  direct: nullable(planHistorySchema),
  regular: nullable(planHistorySchema),
  history_from: nullable(date),
  history_months: integer,
  category: categoryExpenseSchema,
  change_12m: expenseChangeSchema,
  long_run: nullable(longRunSchema),
  long_run_reason: nullable(lit("plan_or_ter_unknown")),
});

export interface Fact<T> {
  state: "known" | "unknown";
  value: T | null;
}
export const factSchema = <T>(inner: Schema<T>): Schema<Fact<T>> => obj<Fact<T>>({
  state: lit("known", "unknown"),
  value: nullable(inner),
});

export interface Identity {
  name: string;
  amc_name: string;
  category: string;
  plan_type: "direct" | "regular" | null;
  option_kind: string | null;
  isin: string | null;
  isin_reinvest: string | null;
}
export const identitySchema = obj<Identity>({
  name: str,
  amc_name: str,
  category: str,
  plan_type: nullable(lit("direct", "regular")),
  option_kind: nullable(str),
  isin: nullable(str),
  isin_reinvest: nullable(str),
});

export interface LatestSource {
  kind: "sid" | "kim" | "factsheet";
  month: string;
}
export const latestSourceSchema = obj<LatestSource>({
  kind: lit("sid", "kim", "factsheet"),
  month: str,
});

export interface ExitLoadSlab {
  days_max: number | null;
  pct: string;
}
export const exitLoadSlabSchema = obj<ExitLoadSlab>({
  days_max: nullable(integer),
  pct: decimal,
});

export interface ExitLoadValue {
  slabs: ExitLoadSlab[];
  effective: string | null;
}
export const exitLoadValueSchema = obj<ExitLoadValue>({
  slabs: arr(exitLoadSlabSchema),
  effective: nullable(date),
});

export interface FactsReady {
  status: "ready";
  latest_source: LatestSource | null;
  facts_as_of: string | null;
  launch_date: Fact<string>;
  objective: Fact<string>;
  min_lumpsum: Fact<string>;
  min_sip: Fact<string>;
  lock_in_months: Fact<number>;
  exit_load: Fact<ExitLoadValue>;
  redemption_days: Fact<number>;
  riskometer: Fact<string>;
  benchmark_name: Fact<string>;
}
export const factsReadySchema = obj<FactsReady>({
  status: lit("ready"),
  latest_source: nullable(latestSourceSchema),
  facts_as_of: nullable(date),
  launch_date: factSchema(date),
  objective: factSchema(str),
  min_lumpsum: factSchema(decimal),
  min_sip: factSchema(decimal),
  lock_in_months: factSchema(integer),
  exit_load: factSchema(exitLoadValueSchema),
  redemption_days: factSchema(integer),
  riskometer: factSchema(str),
  benchmark_name: factSchema(str),
});

export interface FactsUnavailable {
  status: "unavailable";
  reason: "no_source" | "nothing_extracted";
}
export const factsUnavailableSchema = obj<FactsUnavailable>({
  status: lit("unavailable"),
  reason: lit("no_source", "nothing_extracted"),
});

export interface TaxReady {
  status: "ready";
  tax_class: string;
  tax_year: string;
  rule_version: string;
  effective_from: string;
  long_term_after_months: number | null;
  slab_based: boolean;
  stcg_rate_pct: string | null;
  ltcg_rate_pct: string | null;
  ltcg_exemption: string | null;
  stcg_section: string | null;
  ltcg_section: string | null;
}
export const taxReadySchema = obj<TaxReady>({
  status: lit("ready"),
  tax_class: str,
  tax_year: str,
  rule_version: str,
  effective_from: date,
  long_term_after_months: nullable(integer),
  slab_based: bool,
  stcg_rate_pct: nullable(decimal),
  ltcg_rate_pct: nullable(decimal),
  ltcg_exemption: nullable(decimal),
  stcg_section: nullable(str),
  ltcg_section: nullable(str),
});

export interface TaxUnavailable {
  status: "unavailable";
  reason: "no_tax_rule";
}
export const taxUnavailableSchema = obj<TaxUnavailable>({
  status: lit("unavailable"),
  reason: lit("no_tax_rule"),
});

export interface SchemeDetails {
  scheme_id: string;
  as_of: string;
  identity: Identity;
  facts: FactsReady | FactsUnavailable;
  tax: TaxReady | TaxUnavailable;
}
export const schemeDetailsSchema = obj<SchemeDetails>({
  scheme_id: uuid,
  as_of: date,
  identity: identitySchema,
  facts: either(factsReadySchema, factsUnavailableSchema),
  tax: either(taxReadySchema, taxUnavailableSchema),
});

export interface HoldingsUnavailable {
  status: "unavailable";
  reason: "no_holdings" | "before_history_start" | "not_disclosed" | "no_equity_holdings";
  month?: string;
}
export const holdingsUnavailableSchema = obj<HoldingsUnavailable>({
  status: lit("unavailable"),
  reason: lit("no_holdings", "before_history_start", "not_disclosed", "no_equity_holdings"),
  month: optional(date),
});

export interface MonthRef {
  month: string;
  held: boolean;
  source: "main" | "history" | null;
  reason: "before_history_start" | "not_disclosed" | null;
}
export const monthRefSchema = obj<MonthRef>({
  month: date,
  held: bool,
  source: nullable(lit("main", "history")),
  reason: nullable(lit("before_history_start", "not_disclosed")),
});

export interface HoldingsMonths {
  status: "ready";
  scheme_id: string;
  as_of: string;
  computed_at: string;
  latest_month: string;
  history_from: string;
  held_count: number;
  months: MonthRef[];
}
export const holdingsMonthsReadySchema = obj<HoldingsMonths>({
  status: lit("ready"),
  scheme_id: uuid,
  as_of: date,
  computed_at: timestamp,
  latest_month: date,
  history_from: date,
  held_count: integer,
  months: arr(monthRefSchema),
});

export interface Comparison {
  previous_month: string;
  gap_months: number;
}
export const comparisonSchema = obj<Comparison>({
  previous_month: date,
  gap_months: integer,
});

export interface ChangeThresholds {
  change_pct: string;
  highlight_pct: string;
}
export const changeThresholdsSchema = obj<ChangeThresholds>({
  change_pct: decimal,
  highlight_pct: decimal,
});

export interface ChangeCounts {
  new: number | null;
  exited: number | null;
  increased: number | null;
  decreased: number | null;
  renamed: number | null;
  unchanged: number | null;
}
export const changeCountsSchema = obj<ChangeCounts>({
  new: nullable(integer),
  exited: nullable(integer),
  increased: nullable(integer),
  decreased: nullable(integer),
  renamed: nullable(integer),
  unchanged: nullable(integer),
});

export interface StockMove {
  name: string;
  delta: string;
}
export const stockMoveSchema = obj<StockMove>({
  name: str,
  delta: decimal,
});

export interface ChangesSummary {
  stock_count: number;
  top5_weight: string;
  top10_weight: string;
  biggest_increase: StockMove | null;
}
export const changesSummarySchema = obj<ChangesSummary>({
  stock_count: integer,
  top5_weight: decimal,
  top10_weight: decimal,
  biggest_increase: nullable(stockMoveSchema),
});

export interface HoldingChangeRow {
  key: string;
  isin: string | null;
  name: string;
  sector: string;
  weight: string | null;
  previous: string | null;
  change: string | null;
  shares: string | null;
  kind: "new" | "exited" | "increased" | "decreased" | "renamed" | "demerger" | "unchanged" | "no_comparison";
  highlighted: boolean;
  was_name: string | null;
}
export const holdingChangeRowSchema = obj<HoldingChangeRow>({
  key: str,
  isin: nullable(str),
  name: str,
  sector: str,
  weight: nullable(decimal),
  previous: nullable(decimal),
  change: nullable(decimal),
  shares: nullable(decimal),
  kind: lit("new", "exited", "increased", "decreased", "renamed", "demerger", "unchanged", "no_comparison"),
  highlighted: bool,
  was_name: nullable(str),
});

export interface HoldingsChanges {
  status: "ready";
  scheme_id: string;
  as_of: string;
  computed_at: string;
  month: string;
  source: "main" | "history";
  disclosure_as_of: string;
  comparison: Comparison | null;
  thresholds: ChangeThresholds;
  counts: ChangeCounts;
  summary: ChangesSummary;
  rows: HoldingChangeRow[];
}
export const holdingsChangesReadySchema = obj<HoldingsChanges>({
  status: lit("ready"),
  scheme_id: uuid,
  as_of: date,
  computed_at: timestamp,
  month: date,
  source: lit("main", "history"),
  disclosure_as_of: date,
  comparison: nullable(comparisonSchema),
  thresholds: changeThresholdsSchema,
  counts: changeCountsSchema,
  summary: changesSummarySchema,
  rows: arr(holdingChangeRowSchema),
});

export interface RollingUnavailable {
  status: "unavailable";
  reason: "no_prices" | "prices_stale" | "price_data_invalid" | "no_prices_in_52_weeks";
}
export const rollingUnavailableSchema = obj<RollingUnavailable>({
  status: lit("unavailable"),
  reason: lit("no_prices", "prices_stale", "price_data_invalid", "no_prices_in_52_weeks"),
});

export interface RollingHistoryShort {
  status: "unavailable";
  reason: "history_too_short";
  months_needed: number;
  months_held: number;
}
export const rollingHistoryShortSchema = obj<RollingHistoryShort>({
  status: lit("unavailable"),
  reason: lit("history_too_short"),
  months_needed: integer,
  months_held: integer,
});

export interface RollingTenYearShort {
  status: "unavailable";
  reason: "history_under_10_years";
  first_price_date: string;
}
export const rollingTenYearShortSchema = obj<RollingTenYearShort>({
  status: lit("unavailable"),
  reason: lit("history_under_10_years"),
  first_price_date: date,
});

export interface RollingBenchmarkUnavailable {
  key: null;
  label: null;
  status: "unavailable";
  reason: "no_category_benchmark" | "benchmark_history_short" | "benchmark_stale";
}
export const rollingBenchmarkUnavailableSchema = obj<RollingBenchmarkUnavailable>({
  key: researchNull,
  label: researchNull,
  status: lit("unavailable"),
  reason: lit("no_category_benchmark", "benchmark_history_short", "benchmark_stale"),
});

export interface BenchmarkReady {
  key: string;
  label: string;
  status: "ready";
}
export const benchmarkReadySchema = obj<BenchmarkReady>({
  key: str,
  label: str,
  status: lit("ready"),
});

export interface RollingReady {
  status: "ready";
  window_months: number;
  windows_counted: number;
  first_window_end: string;
  last_window_end: string;
  average: string;
  best: string;
  worst: string;
  median: string;
  share_positive: string;
  share_beating_benchmark: string | null;
  benchmark: BenchmarkReady | RollingBenchmarkUnavailable;
  category_median: null;
  category_median_reason: "not_available";
}
export const rollingReadySchema = obj<RollingReady>({
  status: lit("ready"),
  window_months: integer,
  windows_counted: integer,
  first_window_end: date,
  last_window_end: date,
  average: decimal,
  best: decimal,
  worst: decimal,
  median: decimal,
  share_positive: decimal,
  share_beating_benchmark: nullable(decimal),
  benchmark: either(benchmarkReadySchema, rollingBenchmarkUnavailableSchema),
  category_median: researchNull,
  category_median_reason: lit("not_available"),
});

export interface TenYearReady {
  status: "ready";
  start_date: string;
  end_date: string;
  fund_pct: string;
  benchmark_pct: string | null;
  difference_pts: string | null;
  benchmark_reason: "no_category_benchmark" | "benchmark_history_short" | "benchmark_stale" | null;
}
export const tenYearReadySchema = obj<TenYearReady>({
  status: lit("ready"),
  start_date: date,
  end_date: date,
  fund_pct: decimal,
  benchmark_pct: nullable(decimal),
  difference_pts: nullable(decimal),
  benchmark_reason: nullable(lit("no_category_benchmark", "benchmark_history_short", "benchmark_stale")),
});

export interface NavRangeReady {
  status: "ready";
  nav: string;
  nav_date: string;
  low_52_week: string;
  low_date: string;
  high_52_week: string;
  high_date: string;
  pct_below_high: string;
}
export const navRangeReadySchema = obj<NavRangeReady>({
  status: lit("ready"),
  nav: decimal,
  nav_date: date,
  low_52_week: decimal,
  low_date: date,
  high_52_week: decimal,
  high_date: date,
  pct_below_high: decimal,
});

export interface RollingStats {
  status: "ready";
  scheme_id: string;
  as_of: string;
  computed_at: string;
  rolling: RollingReady | RollingHistoryShort | RollingUnavailable;
  ten_year: TenYearReady | RollingTenYearShort | RollingUnavailable;
  nav_range: NavRangeReady | RollingUnavailable;
}
export const rollingStatsReadySchema = obj<RollingStats>({
  status: lit("ready"),
  scheme_id: uuid,
  as_of: date,
  computed_at: timestamp,
  rolling: either(rollingReadySchema, either(rollingHistoryShortSchema, rollingUnavailableSchema)),
  ten_year: either(tenYearReadySchema, either(rollingTenYearShortSchema, rollingUnavailableSchema)),
  nav_range: either(navRangeReadySchema, rollingUnavailableSchema),
});

export interface RiskUnavailable {
  status: "unavailable";
  reason: "metrics_not_ready" | "history_under_24_months";
}
export const riskUnavailableSchema = obj<RiskUnavailable>({
  status: lit("unavailable"),
  reason: lit("metrics_not_ready", "history_under_24_months"),
});

export interface Window {
  start: string;
  end: string;
  months: number;
  months_used: number;
  state: "ready" | "provisional";
}
export const windowSchema = obj<Window>({
  start: date,
  end: date,
  months: integer,
  months_used: integer,
  state: lit("ready", "provisional"),
});

export interface Benchmark {
  key: string | null;
  reason: "no_category_benchmark" | "benchmark_history_short" | null;
}
export const benchmarkSchema = obj<Benchmark>({
  key: nullable(str),
  reason: nullable(lit("no_category_benchmark", "benchmark_history_short")),
});

export interface RiskFree {
  series: string;
  reason: "risk_free_series_missing" | null;
}
export const riskFreeSchema = obj<RiskFree>({
  series: str,
  reason: nullable(lit("risk_free_series_missing")),
});

export interface Peers {
  pool_size: number;
  ranked: number;
  flag: "not_ranked" | "small_peer_group" | "none";
}
export const peersSchema = obj<Peers>({
  pool_size: integer,
  ranked: integer,
  flag: lit("not_ranked", "small_peer_group", "none"),
});

export interface Placement {
  pct: string;
  peers: number;
}
export const placementSchema = obj<Placement>({
  pct: decimal,
  peers: integer,
});

export interface Metric {
  key: "volatility_3y" | "sharpe_3y" | "sortino" | "beta" | "max_drawdown_3y" | "down_capture" | "alpha" | "up_capture" | "information_ratio" | "r_squared";
  value: string | null;
  unit: "percent" | "ratio";
  better: "higher" | "lower" | "none";
  basis: "stored_3y_daily" | "monthly_36m";
  reason: "not_computable" | "no_category_benchmark" | "benchmark_history_short" | "risk_free_series_missing" | null;
  placement: Placement | null;
  placement_reason: "window_shorter_than_peers" | "pool_under_minimum" | null;
  category_median: string | null;
}
export const metricSchema = obj<Metric>({
  key: lit("volatility_3y", "sharpe_3y", "sortino", "beta", "max_drawdown_3y", "down_capture", "alpha", "up_capture", "information_ratio", "r_squared"),
  value: nullable(decimal),
  unit: lit("percent", "ratio"),
  better: lit("higher", "lower", "none"),
  basis: lit("stored_3y_daily", "monthly_36m"),
  reason: nullable(lit("not_computable", "no_category_benchmark", "benchmark_history_short", "risk_free_series_missing")),
  placement: nullable(placementSchema),
  placement_reason: nullable(lit("window_shorter_than_peers", "pool_under_minimum")),
  category_median: nullable(decimal),
});

export interface FundValuationValue {
  value: string | null;
  basis: string | null;
}
export const fundValuationValueSchema = obj<FundValuationValue>({
  value: nullable(decimal),
  basis: nullable(str),
});

export interface FundValuation {
  pe: FundValuationValue;
  pb: FundValuationValue;
}
export const fundValuationSchema = obj<FundValuation>({
  pe: fundValuationValueSchema,
  pb: fundValuationValueSchema,
});

export interface CategoryValuation {
  pe: string | null;
  pb: string | null;
  funds: number;
}
export const categoryValuationSchema = obj<CategoryValuation>({
  pe: nullable(decimal),
  pb: nullable(decimal),
  funds: integer,
});

export interface BenchmarkValuation {
  key: string | null;
  pe: string | null;
  month: string | null;
  reason: "no_index_pe" | null;
}
export const benchmarkValuationSchema = obj<BenchmarkValuation>({
  key: nullable(str),
  pe: nullable(decimal),
  month: nullable(date),
  reason: nullable(lit("no_index_pe")),
});

export interface Valuation {
  as_of: string | null;
  fund: FundValuation;
  category: CategoryValuation;
  benchmark: BenchmarkValuation;
}
export const valuationSchema = obj<Valuation>({
  as_of: nullable(date),
  fund: fundValuationSchema,
  category: categoryValuationSchema,
  benchmark: benchmarkValuationSchema,
});

export interface AgainstPeer {
  scheme_id: string;
  name: string;
  amc_name: string;
  volatility_3y: string | null;
  sharpe_3y: string | null;
  max_drawdown_3y: string | null;
}
export const againstPeerSchema = obj<AgainstPeer>({
  scheme_id: uuid,
  name: str,
  amc_name: str,
  volatility_3y: nullable(decimal),
  sharpe_3y: nullable(decimal),
  max_drawdown_3y: nullable(decimal),
});

export interface RiskSection {
  status: "ready";
  scheme_id: string;
  basis_scheme_id: string;
  idcw_growth_twin: boolean;
  as_of: string;
  computed_at: string;
  window: Window;
  benchmark: Benchmark;
  risk_free: RiskFree;
  peers: Peers;
  metrics: Metric[];
  valuation: Valuation;
  against_peers: AgainstPeer[];
}
export const riskReadySchema = obj<RiskSection>({
  status: lit("ready"),
  scheme_id: uuid,
  basis_scheme_id: uuid,
  idcw_growth_twin: bool,
  as_of: date,
  computed_at: timestamp,
  window: windowSchema,
  benchmark: benchmarkSchema,
  risk_free: riskFreeSchema,
  peers: peersSchema,
  metrics: arr(metricSchema),
  valuation: valuationSchema,
  against_peers: arr(againstPeerSchema),
});

export interface AumPoint {
  period: string;
  aum: string;
}
export const aumPointSchema = obj<AumPoint>({
  period: date,
  aum: decimal,
});

export interface Growth1y {
  value: string | null;
  reason: "history_under_12_months" | null;
}
export const growth1ySchema = obj<Growth1y>({
  value: nullable(decimal),
  reason: nullable(lit("history_under_12_months")),
});

export interface Outflow {
  period: string;
  flow: string;
  estimate: true;
}
export const outflowSchema = obj<Outflow>({
  period: date,
  flow: decimal,
  estimate: lit(true),
});

export interface FlowPoint {
  period: string;
  aum: string;
  change: string | null;
  growth_pct: string | null;
  market_move: string | null;
  flow: string | null;
  estimate: true;
  flow_reason: "first_point" | "no_price_history" | "gap_over_quarter" | "no_price_near_period_end" | null;
}
export const flowPointSchema = obj<FlowPoint>({
  period: date,
  aum: decimal,
  change: nullable(decimal),
  growth_pct: nullable(decimal),
  market_move: nullable(decimal),
  flow: nullable(decimal),
  estimate: lit(true),
  flow_reason: nullable(lit("first_point", "no_price_history", "gap_over_quarter", "no_price_near_period_end")),
});

export interface AumFlows {
  status: "ready";
  scheme_id: string;
  as_of: string;
  computed_at: string;
  basis: "amfi_quarterly" | "disclosure_monthly";
  unit: "rupees";
  flows_are_estimates: true;
  method: "change_minus_market_return";
  latest: AumPoint;
  growth_1y_pct: Growth1y;
  highest: AumPoint;
  biggest_outflow: Outflow | null;
  series: FlowPoint[];
}
export const aumFlowsReadySchema = obj<AumFlows>({
  status: lit("ready"),
  scheme_id: uuid,
  as_of: date,
  computed_at: timestamp,
  basis: lit("amfi_quarterly", "disclosure_monthly"),
  unit: lit("rupees"),
  flows_are_estimates: lit(true),
  method: lit("change_minus_market_return"),
  latest: aumPointSchema,
  growth_1y_pct: growth1ySchema,
  highest: aumPointSchema,
  biggest_outflow: nullable(outflowSchema),
  series: arr(flowPointSchema),
});

// Pin the reason returned by explore/aum_flows.py; the shared backend model permits any string.
export interface AumFlowsUnavailable { status: "unavailable"; reason: "no_aum" }
export const aumFlowsUnavailableSchema = obj<AumFlowsUnavailable>({ status: lit("unavailable"), reason: lit("no_aum") });

export interface ManagerBenchmark {
  key: string | null;
}
export const managerBenchmarkSchema = obj<ManagerBenchmark>({
  key: nullable(str),
});

export interface TrackRecord {
  scheme_id: string;
  name: string;
  category: string;
  category_label: string;
  is_this_fund: boolean;
  managing_since: string | null;
  tenure_years: string | null;
  window_start: string | null;
  window_end: string | null;
  window_clipped: boolean;
  fund_return_pct: string | null;
  benchmark_return_pct: string | null;
  excess_pts: string | null;
  benchmark: ManagerBenchmark;
  reason: string | null;
}
export const trackRecordSchema = obj<TrackRecord>({
  scheme_id: uuid,
  name: str,
  category: str,
  category_label: str,
  is_this_fund: bool,
  managing_since: nullable(date),
  tenure_years: nullable(decimal),
  window_start: nullable(date),
  window_end: nullable(date),
  window_clipped: bool,
  fund_return_pct: nullable(decimal),
  benchmark_return_pct: nullable(decimal),
  excess_pts: nullable(decimal),
  benchmark: managerBenchmarkSchema,
  reason: nullable(str),
});

export interface Manager {
  name: string;
  role: string | null;
  managing_since: string | null;
  tenure_years: string | null;
  total_experience: null;
  total_experience_reason: "not_in_factsheets";
  qualifications: string | null;
  qualifications_reason: "not_in_factsheet" | "no_source" | null;
  qualifications_as_of: string | null;
  other_funds_count: number;
  track_record: TrackRecord[];
}
export const managerModelSchema = obj<Manager>({
  name: str,
  role: nullable(str),
  managing_since: nullable(date),
  tenure_years: nullable(decimal),
  total_experience: researchNull,
  total_experience_reason: lit("not_in_factsheets"),
  qualifications: nullable(str),
  qualifications_reason: nullable(lit("not_in_factsheet", "no_source")),
  qualifications_as_of: nullable(date),
  other_funds_count: integer,
  track_record: arr(trackRecordSchema),
});

export interface ManagerSection {
  status: "ready";
  scheme_id: string;
  as_of: string;
  computed_at: string;
  reference_period: string;
  source: "factsheet";
  managers: Manager[];
}
export const managerReadySchema = obj<ManagerSection>({
  status: lit("ready"),
  scheme_id: uuid,
  as_of: date,
  computed_at: timestamp,
  reference_period: date,
  source: lit("factsheet"),
  managers: arr(managerModelSchema),
});

// Pin the reason returned by explore/manager.py; the shared backend model permits any string.
export interface ManagerUnavailable { status: "unavailable"; reason: "no_manager_data" }
export const managerUnavailableSchema = obj<ManagerUnavailable>({ status: lit("unavailable"), reason: lit("no_manager_data") });

export interface ReportUnavailable {
  status: "unavailable";
  reason: "not_computed_yet" | "pool_under_minimum" | "no_previous_month";
}
export const reportUnavailableSchema = obj<ReportUnavailable>({
  status: lit("unavailable"),
  reason: lit("not_computed_yet", "pool_under_minimum", "no_previous_month"),
});

export interface MissingTag {
  key: "returns" | "consistency" | "risk" | "cost" | "fund_size" | "manager";
  status: "unavailable";
  reason: "history_under_3_years" | "history_under_48_months" | "no_category_benchmark" | "no_risk_data" | "no_cost_data" | "no_size_data" | "no_manager_rows" | "pool_under_minimum";
  band?: "top" | "above" | "middle" | "below" | "bottom" | null;
  expense_ratio_value?: string | null;
  expense_ratio_as_of?: string | null;
}
export const missingTagSchema = obj<MissingTag>({
  key: lit("returns", "consistency", "risk", "cost", "fund_size", "manager"),
  status: lit("unavailable"),
  reason: lit("history_under_3_years", "history_under_48_months", "no_category_benchmark", "no_risk_data", "no_cost_data", "no_size_data", "no_manager_rows", "pool_under_minimum"),
  band: optional(nullable(lit("top", "above", "middle", "below", "bottom"))),
  expense_ratio_value: optional(nullable(decimal)),
  expense_ratio_as_of: optional(nullable(str)),
});

export interface LevelTag {
  key: "returns" | "consistency" | "risk" | "cost" | "fund_size";
  status: "ready";
  band: "top" | "above" | "middle" | "below" | "bottom";
  word: string;
  pct: string;
  peers: number;
  small_peer_group: boolean;
  basis: "ret_3y" | "rolling_3y_vs_category_benchmark" | "volatility_3y" | "ter" | "aum";
}
export const levelTagSchema = obj<LevelTag>({
  key: lit("returns", "consistency", "risk", "cost", "fund_size"),
  status: lit("ready"),
  band: lit("top", "above", "middle", "below", "bottom"),
  word: str,
  pct: decimal,
  peers: integer,
  small_peer_group: bool,
  basis: lit("ret_3y", "rolling_3y_vs_category_benchmark", "volatility_3y", "ter", "aum"),
});

export interface ConsistencyTag {
  status: "ready";
  band: "top" | "above" | "middle" | "below" | "bottom";
  word: string;
  pct: string;
  peers: number;
  small_peer_group: boolean;
  basis: "ret_3y" | "rolling_3y_vs_category_benchmark" | "volatility_3y" | "ter" | "aum";
  key: "consistency";
  wins: number;
  total: number;
  window_months: 36;
}
export const consistencyTagSchema = obj<ConsistencyTag>({
  status: lit("ready"),
  band: lit("top", "above", "middle", "below", "bottom"),
  word: str,
  pct: decimal,
  peers: integer,
  small_peer_group: bool,
  basis: lit("ret_3y", "rolling_3y_vs_category_benchmark", "volatility_3y", "ter", "aum"),
  key: lit("consistency"),
  wins: integer,
  total: integer,
  window_months: lit(36),
});

export interface RiskometerTag {
  key: "risk";
  status: "ready";
  band: null;
  word: string;
  pct: null;
  peers: null;
  small_peer_group: boolean;
  basis: "riskometer";
}
export const riskometerTagSchema = obj<RiskometerTag>({
  key: lit("risk"),
  status: lit("ready"),
  band: researchNull,
  word: str,
  pct: researchNull,
  peers: researchNull,
  small_peer_group: bool,
  basis: lit("riskometer"),
});

export interface ManagerTag {
  key: "manager";
  status: "ready";
  tenure_years: string;
  manager_count: number | null;
  basis: "tenure";
}
export const managerTagSchema = obj<ManagerTag>({
  key: lit("manager"),
  status: lit("ready"),
  tenure_years: decimal,
  manager_count: nullable(integer),
  basis: lit("tenure"),
});

export interface Pool {
  size: number;
  flag: "not_ranked" | "small_peer_group" | "none";
  category_key: string | null;
  plan: string | null;
}
export const poolSchema = obj<Pool>({
  size: integer,
  flag: lit("not_ranked", "small_peer_group", "none"),
  category_key: nullable(str),
  plan: nullable(str),
});

export interface Band {
  code: "top" | "above" | "middle" | "below" | "bottom";
  min_pct: string;
}
export const bandSchema = obj<Band>({
  code: lit("top", "above", "middle", "below", "bottom"),
  min_pct: decimal,
});

export interface ReportCard {
  status: "ready";
  pool: Pool;
  idcw_growth_twin: boolean;
  rank_visible?: boolean;
  bands: Band[];
  tags: (ConsistencyTag | LevelTag | RiskometerTag | ManagerTag | MissingTag)[];
}
export const reportCardSchema = obj<ReportCard>({
  status: lit("ready"),
  pool: poolSchema,
  idcw_growth_twin: bool,
  rank_visible: optional(bool),
  bands: arr(bandSchema),
  tags: arr(either(consistencyTagSchema, either(levelTagSchema, either(riskometerTagSchema, either(managerTagSchema, missingTagSchema))))),
});

export interface ReportPlacement {
  pct: string;
  peers: number;
}
export const reportPlacementSchema = obj<ReportPlacement>({
  pct: decimal,
  peers: integer,
});

export interface ContextItem {
  key: "ret_3y" | "sharpe_3y" | "volatility_3y" | "max_drawdown_3y" | "ter";
  value: string | null;
  unit: "percent" | "ratio";
  better: "higher" | "lower";
  placement: ReportPlacement | null;
  placement_reason: "pool_under_minimum" | "no_value" | null;
  expense_ratio_value?: string | null;
  expense_ratio_as_of?: string | null;
}
export const contextItemSchema = obj<ContextItem>({
  key: lit("ret_3y", "sharpe_3y", "volatility_3y", "max_drawdown_3y", "ter"),
  value: nullable(decimal),
  unit: lit("percent", "ratio"),
  better: lit("higher", "lower"),
  placement: nullable(reportPlacementSchema),
  placement_reason: nullable(lit("pool_under_minimum", "no_value")),
  expense_ratio_value: optional(nullable(decimal)),
  expense_ratio_as_of: optional(nullable(str)),
});

export interface NumbersWithContext {
  status: "ready";
  items: ContextItem[];
}
export const numbersWithContextSchema = obj<NumbersWithContext>({
  status: lit("ready"),
  items: arr(contextItemSchema),
});

export interface StockChange {
  key: "new_stocks" | "exited_stocks";
  direction: "up" | "down";
  count: number;
}
export const stockChangeSchema = obj<StockChange>({
  key: lit("new_stocks", "exited_stocks"),
  direction: lit("up", "down"),
  count: integer,
});

export interface SectorChange {
  key: "sector";
  direction: "up" | "down";
  sector: string;
  delta_pct: string;
}
export const sectorChangeSchema = obj<SectorChange>({
  key: lit("sector"),
  direction: lit("up", "down"),
  sector: str,
  delta_pct: decimal,
});

export interface SameManager {
  key: "manager";
  direction: "same";
}
export const sameManagerSchema = obj<SameManager>({
  key: lit("manager"),
  direction: lit("same"),
});

export interface ChangedManager {
  key: "manager";
  direction: "changed";
  names_added: string[];
  names_removed: string[];
}
export const changedManagerSchema = obj<ChangedManager>({
  key: lit("manager"),
  direction: lit("changed"),
  names_added: arr(str),
  names_removed: arr(str),
});

export interface CostChange {
  key: "cost";
  direction: "same" | "up" | "down";
  from: string;
  to: string;
}
export const costChangeSchema = obj<CostChange>({
  key: lit("cost"),
  direction: lit("same", "up", "down"),
  from: decimal,
  to: decimal,
});

export interface WhatChanged {
  status: "ready";
  month: string | null;
  previous_month: string | null;
  lines: (StockChange | SectorChange | SameManager | ChangedManager | CostChange)[];
}
export const whatChangedSchema = obj<WhatChanged>({
  status: lit("ready"),
  month: nullable(date),
  previous_month: nullable(date),
  lines: arr(either(stockChangeSchema, either(sectorChangeSchema, either(sameManagerSchema, either(changedManagerSchema, costChangeSchema))))),
});
export const expenseHistorySchema = either(expenseHistoryReadySchema, expenseUnavailableSchema);
export const holdingsMonthsSchema = either(holdingsMonthsReadySchema, holdingsUnavailableSchema);
export const holdingsChangesSchema = either(holdingsChangesReadySchema, holdingsUnavailableSchema);
export const rollingStatsSchema = either(rollingStatsReadySchema, rollingUnavailableSchema);
export const riskSchema = either(riskReadySchema, riskUnavailableSchema);
export const aumFlowsSchema = either(aumFlowsReadySchema, aumFlowsUnavailableSchema);
export const managerSchema = either(managerReadySchema, managerUnavailableSchema);

// H4-17 fund at a glance (decision 14, 8 Dec)
export type RiskometerWord = "Low" | "Low to Moderate" | "Moderate" | "Moderately High" | "High" | "Very High";
export interface GlanceRank { status: "ready"; rank: number; peers: number; basis: "ret_3y" }
export interface GlanceRankUnavailable { status: "unavailable"; reason: "not_ranked" | "history_under_3_years" }
export interface GlanceBenchmark { status: "ready"; label: string; fund_pct: string; benchmark_pct: string; difference_pts: string }
export interface GlanceBenchmarkUnavailable { status: "unavailable"; reason: "no_prices" | "history_under_3_years" | "no_category_benchmark" | "benchmark_history_short" | "benchmark_stale" | "price_data_invalid" | "short_history" }
export interface OverviewGlance {
  category_rank: GlanceRank | GlanceRankUnavailable | null;
  riskometer: RiskometerWord | null; riskometer_as_of: string | null;
  min_sip: string | null; min_lumpsum: string | null;
  benchmark: GlanceBenchmark | GlanceBenchmarkUnavailable;
}
export const glanceSchema = obj<OverviewGlance>({
  category_rank: nullable(either(
    obj<GlanceRank>({ status: lit("ready"), rank: count, peers: count, basis: lit("ret_3y") }),
    obj<GlanceRankUnavailable>({ status: lit("unavailable"), reason: lit("not_ranked", "history_under_3_years") }),
  )),
  riskometer: nullable(lit("Low", "Low to Moderate", "Moderate", "Moderately High", "High", "Very High")),
  riskometer_as_of: nullable(date), min_sip: nullable(decimal), min_lumpsum: nullable(decimal),
  benchmark: either(
    obj<GlanceBenchmark>({ status: lit("ready"), label: str, fund_pct: decimal, benchmark_pct: decimal, difference_pts: decimal }),
    obj<GlanceBenchmarkUnavailable>({ status: lit("unavailable"), reason: lit("no_prices", "history_under_3_years", "no_category_benchmark", "benchmark_history_short", "benchmark_stale", "price_data_invalid", "short_history") }),
  ),
});

// X4 research depth (H4-15b): sector history and fund updates. Weights and differences are percent points.
export type SectorMonths = 12 | 24 | 36;
export interface SectorWeight { sector: string; weight: string }
export interface AssetMix { equity: string; debt: string; cash: string; other: string }
export interface MarketCapMix { large: string; mid: string; small: string; other: string }
export interface MonthAllocation {
  month: string; source: "main" | "history"; asset_mix: AssetMix; market_cap: MarketCapMix; sectors: SectorWeight[];
}
export interface SectorChanges { sector: string; changes: string[] }
export interface SectorRotation { months: string[]; sectors: SectorChanges[] }
export interface CategorySector extends SectorWeight { category_average: string; difference: string }
export interface SectorCategoryReady { status: "ready"; as_of_month: string; pool_size: number; sectors: CategorySector[] }
export interface SectorCategoryUnavailable {
  status: "unavailable"; reason: "pool_under_minimum" | "no_equity_holdings" | "metrics_not_ready"; pool_size: number;
}
export interface SectorHistory {
  status: "ready"; scheme_id: string; as_of: string; computed_at: string; requested_months: number;
  months_returned: number; limited: boolean; history_from: string | null; months: MonthAllocation[];
  rotation: SectorRotation; vs_category: SectorCategoryReady | SectorCategoryUnavailable;
}
export interface SectorHistoryUnavailable { status: "unavailable"; reason: "no_holdings" }
const sectorWeightSchema = obj<SectorWeight>({ sector: str, weight: decimal });
export const sectorHistoryReadySchema = obj<SectorHistory>({
  status: lit("ready"),
  scheme_id: uuid,
  as_of: date,
  computed_at: timestamp,
  requested_months: integer,
  months_returned: integer,
  limited: bool,
  history_from: nullable(date),
  months: arr(obj<MonthAllocation>({
    month: date,
    source: lit("main", "history"),
    asset_mix: obj<AssetMix>({ equity: decimal, debt: decimal, cash: decimal, other: decimal }),
    market_cap: obj<MarketCapMix>({ large: decimal, mid: decimal, small: decimal, other: decimal }),
    sectors: arr(sectorWeightSchema),
  })),
  rotation: obj<SectorRotation>({ months: arr(date), sectors: arr(obj<SectorChanges>({ sector: str, changes: arr(decimal) })) }),
  vs_category: either(
    obj<SectorCategoryReady>({ status: lit("ready"), as_of_month: date, pool_size: integer,
      sectors: arr(obj<CategorySector>({ sector: str, weight: decimal, category_average: decimal, difference: decimal })) }),
    obj<SectorCategoryUnavailable>({ status: lit("unavailable"),
      reason: lit("pool_under_minimum", "no_equity_holdings", "metrics_not_ready"), pool_size: integer }),
  ),
});
export const sectorHistoryUnavailableSchema = obj<SectorHistoryUnavailable>({ status: lit("unavailable"), reason: lit("no_holdings") });
export const sectorHistorySchema = either(sectorHistoryReadySchema, sectorHistoryUnavailableSchema);

export type UpdateFilterKind = "manager_change" | "strategy" | "portfolio" | "regulatory" | "flows";
export type UpdateNewsKind = UpdateFilterKind | "other";
export type UpdateCode = "manager_added" | "manager_left" | "ter_up" | "ter_down" | "month_published" | "portfolio_move";
export interface UpdateItem {
  id: string; origin: "news" | "unifolio"; kind: UpdateNewsKind; official: boolean; headline: string;
  code: UpdateCode | null; facts: Record<string, string | number> | null; source_label: string; occurred_on: string; url: string | null;
  link_kind?: "source" | "fund_page" | "none";
}
export interface UpdateKindCounts {
  all: number; manager_change: number; strategy: number; portfolio: number; regulatory: number; flows: number; other: number;
}
export interface FundUpdates {
  status: "ready"; scheme_id: string; as_of: string; computed_at: string;
  kind: UpdateFilterKind | null; kind_counts: UpdateKindCounts; items: UpdateItem[];
}
// Pin the reason returned by explore/fund_updates.py; the shared backend model permits any string.
export interface FundUpdatesUnavailable { status: "unavailable"; reason: "no_updates" }
const updateFilterKinds: UpdateFilterKind[] = ["manager_change", "strategy", "portfolio", "regulatory", "flows"];
// Template facts are string or integer values keyed by placeholder name (backend dict[str, str | int]).
const updateFacts: Schema<Record<string, string | number>> = { check: (value, path) => {
  if (typeof value !== "object" || value === null || Array.isArray(value)) return [`${path}: expected object`];
  return Object.entries(value).flatMap(([key, entry]) =>
    typeof entry === "string" || (typeof entry === "number" && Number.isInteger(entry)) ? [] : [`${path}.${key}: expected string or integer`]);
} };
export const fundUpdatesReadySchema = obj<FundUpdates>({
  status: lit("ready"),
  scheme_id: uuid,
  as_of: date,
  computed_at: timestamp,
  kind: nullable(lit(...updateFilterKinds)),
  kind_counts: obj<UpdateKindCounts>({ all: count, manager_change: count, strategy: count, portfolio: count,
    regulatory: count, flows: count, other: count }),
  items: arr(obj<UpdateItem>({
    id: str,
    origin: lit("news", "unifolio"),
    kind: lit<UpdateNewsKind>(...updateFilterKinds, "other"),
    official: bool,
    headline: str,
    code: nullable(lit<UpdateCode>("manager_added", "manager_left", "ter_up", "ter_down", "month_published", "portfolio_move")),
    facts: nullable(updateFacts),
    source_label: str,
    occurred_on: date,
    url: nullable(str),
    link_kind: optional(lit("source", "fund_page", "none")),
  })),
});
export const fundUpdatesUnavailableSchema = obj<FundUpdatesUnavailable>({ status: lit("unavailable"), reason: lit("no_updates") });
export const fundUpdatesSchema = either(fundUpdatesReadySchema, fundUpdatesUnavailableSchema);

// X4-26 score card and methodology (X4-14 routes). Scores, raws, weights and changes are decimal strings.
export type ScoreState = "ready" | "held" | "provisional" | "data_incomplete" | "small_peer_group" | "not_scored";
export type NotScoredReason = "plan_unknown" | "out_of_scope" | "small_group" | "history_under_3_years" | "no_published_score";
export type ScoreBand = "Excellent" | "Good" | "Average" | "Below Average" | "Weak";
export type ScoreBarKey = "rolling_returns" | "beats_benchmark" | "market_capture" | "information_ratio" | "sortino" | "valuation" | "cost";
export interface ScoreBar { key: ScoreBarKey; score: string | null; raw: string | null; weight: string; neutral: boolean }
export interface PreviousScore { as_of: string; score: string | null; band: ScoreBand | null }
/** The backend ScoreCard; renamed because the component is ScoreCard. */
export interface FundScore {
  status: "ready"; scheme_id: string; basis_scheme_id: string; idcw_growth_twin: boolean; as_of: string; computed_at: string;
  state: ScoreState; reason: NotScoredReason | null; text_key: `not_scored.${NotScoredReason}` | null;
  not_scored_reason?: QaNotScoredReason | null;
  score: string | null; band: ScoreBand | null; score_as_of: string | null; methodology_version: string | null;
  category: string | null; plan: "direct" | "regular" | null; rank: number | null; rank_visible: boolean;
  peer_count: number | null; peer_scores: string[]; flags: string[]; incomplete_metrics: string[];
  held_since: string | null; previous: PreviousScore | null; change: string | null; bars: ScoreBar[];
  display_only: Record<string, string | null>;
}
export interface ScoreUnavailable { status: "unavailable"; reason: "score_off" }
export interface MethodologySection { key: string; title: string; paragraphs: string[] }
export interface ScoreMethodology { status: "ready"; methodology_version: string; sections: MethodologySection[] }
// score_off: explore.score_visible is off, so the page reveals nothing (owner, 8 Dec).
export interface MethodologyUnavailable { status: "unavailable"; reason: "methodology_missing" | "score_off" }
const notScoredReasons: NotScoredReason[] = ["plan_unknown", "out_of_scope", "small_group", "history_under_3_years", "no_published_score"];
const scoreBands: ScoreBand[] = ["Excellent", "Good", "Average", "Below Average", "Weak"];
const scoreBand = nullable(lit(...scoreBands));
// Backend display_only is dict[str, str | None]; its values are metric figures, so decimal strings.
const displayOnly: Schema<Record<string, string | null>> = { check: (value, path) => {
  if (typeof value !== "object" || value === null || Array.isArray(value)) return [`${path}: expected object`];
  return Object.entries(value).flatMap(([key, entry]) => nullable(decimal).check(entry, `${path}.${key}`));
} };
// reason, text_key and band are plain str on the backend model; pin the values score_card.py and score_config.py produce.
export const scoreReadySchema = obj<FundScore>({
  status: lit("ready"),
  scheme_id: uuid,
  basis_scheme_id: uuid,
  idcw_growth_twin: bool,
  as_of: date,
  computed_at: timestamp,
  state: lit<ScoreState>("ready", "held", "provisional", "data_incomplete", "small_peer_group", "not_scored"),
  reason: nullable(lit(...notScoredReasons)),
  text_key: nullable(lit(...notScoredReasons.map((reason) => `not_scored.${reason}` as const))),
  not_scored_reason: optional(nullable(lit<QaNotScoredReason>(
    "debt", "liquid", "arbitrage", "index", "sectoral_thematic", "hybrid", "solution_oriented",
    "fund_of_funds", "history_under_3_years", "small_group", "plan_unknown", "data_missing",
  ))),
  score: nullable(decimal),
  band: scoreBand,
  score_as_of: nullable(date),
  methodology_version: nullable(str),
  category: nullable(str),
  plan: nullable(lit("direct", "regular")),
  rank: nullable(count),
  rank_visible: bool,
  peer_count: nullable(count),
  peer_scores: arr(decimal),
  flags: arr(str),
  incomplete_metrics: arr(str),
  held_since: nullable(date),
  previous: nullable(obj<PreviousScore>({ as_of: date, score: nullable(decimal), band: scoreBand })),
  change: nullable(decimal),
  bars: arr(obj<ScoreBar>({
    key: lit<ScoreBarKey>("rolling_returns", "beats_benchmark", "market_capture", "information_ratio", "sortino", "valuation", "cost"),
    score: nullable(decimal), raw: nullable(decimal), weight: decimal, neutral: bool,
  })),
  display_only: displayOnly,
});
export const scoreUnavailableSchema = obj<ScoreUnavailable>({ status: lit("unavailable"), reason: lit("score_off") });
export const scoreSchema = either(scoreReadySchema, scoreUnavailableSchema);
export const methodologyReadySchema = obj<ScoreMethodology>({
  status: lit("ready"), methodology_version: str,
  sections: arr(obj<MethodologySection>({ key: str, title: str, paragraphs: arr(str) })),
});
export const methodologyUnavailableSchema = obj<MethodologyUnavailable>({ status: lit("unavailable"), reason: lit("methodology_missing", "score_off") });
export const methodologySchema = either(methodologyReadySchema, methodologyUnavailableSchema);
// H4-18 growth of 10,000 and returns table (decision 14, 8 Dec)
export type GrowthPeriod = "1M" | "3M" | "6M" | "1Y" | "3Y" | "5Y" | "10Y" | "max";
export interface GrowthChartPoint { date: string; fund: string; benchmark: string | null }
export interface GrowthReady {
  status: "ready"; scheme_id: string; as_of: string; computed_at: string; period: GrowthPeriod;
  start_date: string; end_date: string; clamped: boolean; principal: string; points: GrowthChartPoint[];
  benchmark: BenchmarkReady | RollingBenchmarkUnavailable; category_average: null; category_average_reason: "not_available";
}
export type ReturnsKey = "1M" | "6M" | "1Y" | "3Y" | "5Y" | "10Y" | "since_launch";
export interface ReturnsPeriod {
  key: ReturnsKey; annualised: boolean; start_date: string | null; fund_pct: string | null;
  benchmark_pct: string | null; category_pct: string | null; difference_pts: string | null;
}
export interface ReturnsTable {
  status: "ready"; scheme_id: string; as_of: string; computed_at: string; plan: "direct" | "regular" | null;
  end_date: string; periods: ReturnsPeriod[]; benchmark: BenchmarkReady | RollingBenchmarkUnavailable;
  category_pool_size: number | null; category_as_of: string | null; category_reason: "metrics_not_ready" | "pool_under_minimum" | null;
}
export interface PerfUnavailable { status: "unavailable"; reason: "no_prices" | "price_data_invalid" }
export const perfUnavailableSchema = obj<PerfUnavailable>({ status: lit("unavailable"), reason: lit("no_prices", "price_data_invalid") });
export const growthReadySchema = obj<GrowthReady>({
  status: lit("ready"), scheme_id: uuid, as_of: date, computed_at: timestamp,
  period: lit("1M", "3M", "6M", "1Y", "3Y", "5Y", "10Y", "max"), start_date: date, end_date: date,
  clamped: bool, principal: decimal, points: arr(obj<GrowthChartPoint>({ date, fund: decimal, benchmark: nullable(decimal) })),
  benchmark: either(benchmarkReadySchema, rollingBenchmarkUnavailableSchema), category_average: researchNull, category_average_reason: lit("not_available"),
});
export const growthSchema = either(growthReadySchema, perfUnavailableSchema);
export const returnsReadySchema = obj<ReturnsTable>({
  status: lit("ready"), scheme_id: uuid, as_of: date, computed_at: timestamp, plan: nullable(lit("direct", "regular")), end_date: date,
  periods: arr(obj<ReturnsPeriod>({ key: lit("1M", "6M", "1Y", "3Y", "5Y", "10Y", "since_launch"), annualised: bool,
    start_date: nullable(date), fund_pct: nullable(decimal), benchmark_pct: nullable(decimal), category_pct: nullable(decimal), difference_pts: nullable(decimal) })),
  benchmark: either(benchmarkReadySchema, rollingBenchmarkUnavailableSchema), category_pool_size: nullable(count), category_as_of: nullable(date),
  category_reason: nullable(lit("metrics_not_ready", "pool_under_minimum")),
});
export const returnsSchema = either(returnsReadySchema, perfUnavailableSchema);
