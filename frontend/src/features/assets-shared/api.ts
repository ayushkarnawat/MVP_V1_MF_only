import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "@/lib/apiClient";
import { getToken } from "../auth/session";
import type { AssetConsent, DataSource } from "./types";

export function assetQuery(query: object): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null) params.set(key, String(value));
  }
  return params.toString();
}

const _consentRequiredListeners = new Set<() => void>();

export function onAssetConsentRequired(listener: () => void): () => void {
  _consentRequiredListeners.add(listener);
  return () => {
    _consentRequiredListeners.delete(listener);
  };
}

function isAssetConsentRequired(detail: unknown): boolean {
  if (detail === "asset_consent_required") return true;
  if (typeof detail !== "object" || detail === null) return false;
  const obj = detail as { code?: unknown; detail?: unknown };
  if (obj.code === "asset_consent_required" || obj.detail === "asset_consent_required") {
    return true;
  }
  if (typeof obj.detail === "object" && obj.detail !== null) {
    return (obj.detail as { code?: unknown }).code === "asset_consent_required";
  }
  return false;
}

async function request(path: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers);
  const token = getToken();
  if (token) headers.set("Authorization", "Bearer " + token);
  const response = await cachedFetch(API_BASE_URL + path, { ...options, headers });
  if (!response.ok) {
    const detail = await parseErrorDetail(response);
    // Not for the consent question itself: it also answers this when no text is published, and asking again
    // would never end.
    if (response.status === 403 && path !== "/assets/consent" && isAssetConsentRequired(detail)) {
      for (const listener of _consentRequiredListeners) {
        listener();
      }
    }
    throw new ApiError(response.status, detail);
  }
  return response;
}

export async function assetGet<T>(path: string, options?: RequestInit): Promise<T> {
  return (await request(path, options)).json();
}

export async function assetWrite<T>(path: string, method: "POST" | "PATCH", body: object): Promise<T> {
  const response = await request(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  invalidateApiCache();
  return response.json();
}

export function getAssetConsent(): Promise<AssetConsent> {
  return assetGet("/assets/consent", { cache: "no-store" });
}

async function changeConsent(method: "POST" | "DELETE"): Promise<void> {
  await request("/assets/consent", { method });
  invalidateApiCache();
}

export function postAssetConsent(): Promise<void> { return changeConsent("POST"); }
export function deleteAssetConsent(): Promise<void> { return changeConsent("DELETE"); }
export function getDataSources(): Promise<DataSource[]> { return assetGet("/assets/data-sources"); }
