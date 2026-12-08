import { type Schema, arr, bool, either, lit, nullable, obj, optional, str } from "../individual-fund/fixtures/schema";
import type { SummaryResponse } from "../individual-fund/types";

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
export interface OverviewResult {
  scheme_id: string; as_of: string; computed_at: string;
  facts: {
    nav: string | null; nav_date: string | null; size: string | null; cost: string | null;
    return_3y_pct: string | null; low_52_week: string | null; high_52_week: string | null;
    first_price_date: string | null;
  };
  report_card: NotComputed; what_changed: NotComputed;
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
const notComputed = obj<NotComputed>({ status: lit("unavailable"), reason: lit("not_computed_yet") });
export const overviewSchema = obj<OverviewResult>({ scheme_id: uuid, as_of: date, computed_at: timestamp,
  facts: obj<OverviewResult["facts"]>({ nav: money, nav_date: nullable(date), size: money, cost: money,
    return_3y_pct: money, low_52_week: money, high_52_week: money, first_price_date: nullable(date) }),
  report_card: notComputed, what_changed: notComputed });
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
