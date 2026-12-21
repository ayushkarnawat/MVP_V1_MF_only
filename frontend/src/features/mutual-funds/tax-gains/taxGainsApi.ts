import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "../../../lib/apiClient";
import { getToken } from "../../auth/session";
import type { TaxGainsResponse, TaxScope } from "./taxGainsTypes";

async function authFetch(path: string): Promise<Response> {
  const token = getToken();
  const headers = new Headers();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await cachedFetch(`${API_BASE_URL}${path}`, { headers });
  if (!res.ok) {
    const errorPayload = await parseErrorDetail(res);
    throw new ApiError(res.status, errorPayload);
  }
  return res;
}

export async function getTaxGains(scope: TaxScope, taxYear?: string): Promise<TaxGainsResponse> {
  const basePath =
    scope === "family"
      ? "/household/aggregate/tax-gains"
      : `/household-members/${encodeURIComponent(scope)}/tax-gains`;
  const query = taxYear ? `?tax_year=${encodeURIComponent(taxYear)}` : "";
  const res = await authFetch(`${basePath}${query}`);
  return (await res.json()) as TaxGainsResponse;
}

export async function getTaxYears(): Promise<string[]> {
  const res = await authFetch("/tax-gains/years");
  const body = (await res.json()) as { available_years: string[] };
  return body.available_years;
}
