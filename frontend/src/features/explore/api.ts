import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "@/lib/apiClient";
import { getToken } from "../auth/session";
import type { CalcSeriesResult, FitConsent, FitResult, FitUnavailable, HomeFacts, HomePortfolio, OverviewResult, SearchResult } from "./types";
import type { AmcDirectory, CategoriesResult, CategoryFundList, ExploreMeasure, ExplorePlan, FundList, ListQuery, WatchlistItem, WatchlistResult } from "./types";

export type { ListQuery } from "./types";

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
export function getWatchlist(signal?: AbortSignal): Promise<WatchlistResult> {
  return get("/explore/watchlist", { signal, cache: "no-store" });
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
