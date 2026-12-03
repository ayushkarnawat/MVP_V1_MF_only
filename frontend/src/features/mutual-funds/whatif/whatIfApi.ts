import { API_BASE_URL, ApiError, parseErrorDetail } from "../../../lib/apiClient";
import { getToken } from "../../auth/session";
import type { FundSearchResult, SaveWhatIfBody, SavedWhatIfNote, WhatIfRequest, WhatIfResult } from "./whatIfTypes";

async function request<T>(path: string, options: RequestInit): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body) headers.set("Content-Type", "application/json");
  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  return response.json() as Promise<T>;
}

export function runWhatIf(body: WhatIfRequest, signal?: AbortSignal): Promise<WhatIfResult> {
  return request("/what-if", { method: "POST", body: JSON.stringify(body), signal });
}

export function searchFunds(q: string, signal?: AbortSignal): Promise<FundSearchResult[]> {
  const query = q.trim();
  return query.length < 2 ? Promise.resolve([]) : request(`/what-if/funds?q=${encodeURIComponent(query)}`, { signal });
}

export function saveWhatIfNote(body: SaveWhatIfBody): Promise<SavedWhatIfNote> {
  return request("/what-if/save", { method: "POST", body: JSON.stringify(body) });
}
