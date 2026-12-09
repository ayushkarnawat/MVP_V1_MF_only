import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "@/lib/apiClient";
import { getToken } from "../auth/session";
import type { FundScoresPayload, FundScoresUnavailable } from "./types";

/** Scope is the analytics scope: "combined" or a household member UUID. */
export async function fetchFundScores(scope: string): Promise<FundScoresPayload | FundScoresUnavailable> {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await cachedFetch(`${API_BASE_URL}/analytics/fund-scores?${new URLSearchParams({ scope })}`, { headers, cache: "no-store" });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  return response.json();
}
