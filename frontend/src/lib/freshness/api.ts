import { getToken } from "@/features/auth/session";
import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "../apiClient";
import type { FreshnessResponse } from "./types";

export async function getFreshness(): Promise<FreshnessResponse> {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await cachedFetch(`${API_BASE_URL}/freshness`, { headers, cache: "no-store" });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  return response.json();
}
