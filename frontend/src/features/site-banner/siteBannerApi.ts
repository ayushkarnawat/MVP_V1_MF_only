import { API_BASE_URL } from "../../lib/apiClient";
import { siteBannerCopy } from "./siteBannerCopy";
export interface SiteBannerData { text: string; tone: "info" | "warn" }
export async function fetchSiteBanner(): Promise<SiteBannerData | null> {
  const response = await fetch(`${API_BASE_URL}/site-banner`, { credentials: "same-origin", cache: "no-store", headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(siteBannerCopy.NEW_unavailable); return response.json();
}
