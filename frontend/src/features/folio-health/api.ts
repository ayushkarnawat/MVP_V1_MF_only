import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "../../lib/apiClient";
import { getToken } from "../auth/session";
import type { FolioHealthOut } from "./types";
async function request(path: string, method = "GET"): Promise<Response> {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await cachedFetch(`${API_BASE_URL}${path}`, { method, headers, cache: "no-store" });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  if (method !== "GET") invalidateApiCache();
  return response;
}
export async function getFolioHealth(p: { memberId?: string; view?: "attention" | "all" }): Promise<FolioHealthOut> {
  const query = new URLSearchParams();
  if (p.memberId !== undefined) query.set("member_id", p.memberId);
  if (p.view !== undefined) query.set("view", p.view);
  return (await request(`/folio-health${query.size ? `?${query}` : ""}`)).json();
}
export async function markSubmitted(folioId: string, check: string): Promise<void> {
  await request(`/folio-health/${encodeURIComponent(folioId)}/${encodeURIComponent(check)}/submitted`, "POST");
}
export async function dismissMissing(folioId: string): Promise<void> {
  await request(`/folio-health/${encodeURIComponent(folioId)}/missing/dismiss`, "POST");
}
