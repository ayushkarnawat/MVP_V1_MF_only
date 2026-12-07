import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "@/lib/apiClient";
import { getToken } from "../auth/session";
import type { CalcSeriesResult, FitConsent, FitResult, FitUnavailable, HomeFacts, HomePortfolio, OverviewResult, SearchResult } from "./types";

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
