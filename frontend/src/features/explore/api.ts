import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "@/lib/apiClient";
import { getToken } from "../auth/session";
import type { CalcSeriesResult, FitConsent, FitResult, FitUnavailable, HomeFacts, HomePortfolio, OverviewResult, SearchResult } from "./types";
import type { AmcDirectory, CategoriesResult, CategoryFundList, ExploreMeasure, ExplorePlan, FundList, ListQuery, WatchlistItem, WatchlistResult } from "./types";
import type { CompareResult, ScenarioResult, ScreenerQuery, ScreenerResult, StockFundsResult } from "./types";
import type { SimilarFundsResult } from "./types";
import type { ExpenseHistory, ExpenseUnavailable, SchemeDetails, HoldingsMonths, HoldingsUnavailable, HoldingsChanges, RollingStats, RollingUnavailable, RollingWindow, RiskSection, RiskUnavailable, AumFlows, AumFlowsUnavailable, ManagerSection, ManagerUnavailable } from "./types";
import type { FundUpdates, FundUpdatesUnavailable, SectorHistory, SectorHistoryUnavailable, SectorMonths, UpdateFilterKind } from "./types";
import type { FundScore, MethodologyUnavailable, ScoreMethodology, ScoreUnavailable } from "./types";

export type { ListQuery } from "./types";
export type { ScreenerQuery } from "./types";

async function request(path: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await cachedFetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  return response;
}

async function get<T>(path: string, options?: RequestInit): Promise<T> {
  return (await request(path, options)).json();
}

export function searchFunds(q: string, signal?: AbortSignal): Promise<SearchResult> {
  return get(`/explore/search?${new URLSearchParams({ q })}`, { signal });
}
export function getExploreHome(signal?: AbortSignal): Promise<HomeFacts> {
  return get("/explore/home", { signal });
}
export function getHomePortfolio(scope = "family", signal?: AbortSignal): Promise<HomePortfolio> {
  return get(`/explore/home/portfolio?${new URLSearchParams({ scope })}`, { signal });
}
export function getPortfolioFit(schemeId: string, scope: string): Promise<FitResult | FitUnavailable> {
  // Fit is consent-sensitive; an old accepted result must not survive withdrawal.
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/portfolio-fit?${new URLSearchParams({ scope })}`, { cache: "no-store" });
}
export function getFundOverview(schemeId: string): Promise<OverviewResult> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/overview`);
}
export function getCalcSeries(schemeId: string): Promise<CalcSeriesResult> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/calc-series`);
}
export function getFitConsent(): Promise<FitConsent> {
  return get("/explore/portfolio-fit/consent", { cache: "no-store" });
}
export async function postFitConsent(action: "give" | "withdraw" = "give"): Promise<void> {
  await request("/explore/portfolio-fit/consent", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action }) });
  invalidateApiCache();
}

function listQuery(query?: ListQuery & { group?: string; measure?: ExploreMeasure }): string {
  const params = new URLSearchParams();
  for (const key of ["group", "plan", "measure", "sort", "dir", "page", "size", "scope", "q"] as const) {
    const value = query?.[key];
    if (value !== undefined) params.set(key, String(value));
  }
  const encoded = params.toString();
  return encoded ? `?${encoded}` : "";
}

export function getCategories(opts?: { plan?: ExplorePlan; measure?: ExploreMeasure; scope?: string }, signal?: AbortSignal): Promise<CategoriesResult> {
  return get(`/explore/categories${listQuery(opts)}`, { signal });
}
export function getCategoryFunds(categoryKey: string, query?: ListQuery & { group?: string }, signal?: AbortSignal): Promise<CategoryFundList> {
  return get(`/explore/categories/${encodeURIComponent(categoryKey)}/funds${listQuery(query)}`, { signal });
}
export function getAmcs(opts?: { plan?: ExplorePlan }, signal?: AbortSignal): Promise<AmcDirectory> {
  return get(`/explore/amcs${listQuery(opts)}`, { signal });
}
export function getAmcFunds(amcKey: string, query?: ListQuery, signal?: AbortSignal): Promise<FundList> {
  return get(`/explore/amcs/${encodeURIComponent(amcKey)}/funds${listQuery(query)}`, { signal });
}
export function getWatchlist(signal?: AbortSignal, scope?: string): Promise<WatchlistResult> {
  const query = scope && scope !== "family" ? `?${new URLSearchParams({ scope })}` : "";
  return get(`/explore/watchlist${query}`, { signal, cache: "no-store" });
}
export async function putWatchlist(schemeId: string, alerts?: boolean): Promise<WatchlistItem> {
  const response = await request(`/explore/watchlist/${encodeURIComponent(schemeId)}`, {
    method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(alerts === undefined ? {} : { alerts }),
  });
  invalidateApiCache();
  return response.json();
}
export async function deleteWatchlist(schemeId: string): Promise<void> {
  await request(`/explore/watchlist/${encodeURIComponent(schemeId)}`, { method: "DELETE" });
  invalidateApiCache();
}

function marketQuery<T extends object>(query: T | undefined, keys: readonly (keyof T)[]): string {
  const params = new URLSearchParams();
  for (const key of keys) {
    const value = query?.[key];
    if (value !== undefined) params.set(String(key), String(value));
  }
  const encoded = params.toString();
  return encoded ? `?${encoded}` : "";
}
export function getScreener(query?: ScreenerQuery, signal?: AbortSignal): Promise<ScreenerResult> {
  return get(`/explore/funds${marketQuery(query, ["category", "amc", "plan", "cost_max", "size_min", "ret3y_min", "risk", "history_min", "sort", "dir", "page", "size", "scope"])}`, { signal });
}
export function getCompare(ids: readonly string[], opts?: { scope?: string }, signal?: AbortSignal): Promise<CompareResult> {
  return get(`/explore/compare${marketQuery({ ids: ids.join(","), scope: opts?.scope }, ["ids", "scope"])}`, { signal, cache: "no-store" });
}
export function getStockFunds(isin: string, query?: { plan?: ExplorePlan; page?: number; size?: number; scope?: string }, signal?: AbortSignal): Promise<StockFundsResult> {
  return get(`/explore/stocks/${encodeURIComponent(isin)}/funds${marketQuery(query, ["plan", "page", "size", "scope"])}`, { signal });
}
export function getFundScenarios(schemeId: string, signal?: AbortSignal): Promise<ScenarioResult> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/scenarios`, { signal });
}
export function getSimilarFunds(schemeId: string, signal?: AbortSignal): Promise<SimilarFundsResult> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/similar`, { signal });
}

// X4 research depth (H4-15)
export function getExpenseHistory(schemeId: string, signal?: AbortSignal): Promise<ExpenseHistory | ExpenseUnavailable> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/expense-history`, { signal });
}
export function getSchemeDetails(schemeId: string, signal?: AbortSignal): Promise<SchemeDetails> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/scheme-details`, { signal });
}
export function getHoldingsMonths(schemeId: string, signal?: AbortSignal): Promise<HoldingsMonths | HoldingsUnavailable> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/months`, { signal });
}
export function getHoldingsChanges(schemeId: string, month?: string, signal?: AbortSignal): Promise<HoldingsChanges | HoldingsUnavailable> {
  const params = new URLSearchParams();
  if (month !== undefined) params.set("month", month);
  const query = params.toString();
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/holdings-changes${query ? `?${query}` : ""}`, { signal });
}
export function getRollingStats(schemeId: string, window?: RollingWindow, signal?: AbortSignal): Promise<RollingStats | RollingUnavailable> {
  const params = new URLSearchParams();
  if (window !== undefined) params.set("window", String(window));
  const query = params.toString();
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/rolling-stats${query ? `?${query}` : ""}`, { signal });
}
export function getFundRisk(schemeId: string, signal?: AbortSignal): Promise<RiskSection | RiskUnavailable> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/risk`, { signal });
}
export function getAumFlows(schemeId: string, signal?: AbortSignal): Promise<AumFlows | AumFlowsUnavailable> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/aum-flows`, { signal });
}
export function getFundManager(schemeId: string, signal?: AbortSignal): Promise<ManagerSection | ManagerUnavailable> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/manager`, { signal });
}
export function getFundSectors(schemeId: string, months: SectorMonths, signal?: AbortSignal): Promise<SectorHistory | SectorHistoryUnavailable> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/sectors?${new URLSearchParams({ months: String(months) })}`, { signal });
}
export function getFundUpdates(schemeId: string, kind?: UpdateFilterKind, signal?: AbortSignal): Promise<FundUpdates | FundUpdatesUnavailable> {
  const query = kind === undefined ? "" : `?${new URLSearchParams({ kind })}`;
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/updates${query}`, { signal });
}
export function getFundScore(schemeId: string, signal?: AbortSignal): Promise<FundScore | ScoreUnavailable> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/score`, { signal });
}
export function getScoreMethodology(signal?: AbortSignal): Promise<ScoreMethodology | MethodologyUnavailable> {
  return get("/explore/score/methodology", { signal });
}

// H4-18 growth and returns reference data.
import type { GrowthPeriod, GrowthReady, PerfUnavailable, ReturnsTable } from "./types";
export function getFundGrowth(schemeId: string, period?: GrowthPeriod, signal?: AbortSignal): Promise<GrowthReady | PerfUnavailable> {
  const params = new URLSearchParams();
  if (period !== undefined) params.set("period", period);
  const query = params.toString();
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/growth${query ? `?${query}` : ""}`, { signal });
}
export function getFundReturns(schemeId: string, signal?: AbortSignal): Promise<ReturnsTable | PerfUnavailable> {
  return get(`/explore/funds/${encodeURIComponent(schemeId)}/returns`, { signal });
}
