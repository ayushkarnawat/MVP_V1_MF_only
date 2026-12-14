import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "@/lib/apiClient";
import { getToken } from "@/features/auth/session";
import { useFundSection } from "@/features/individual-fund/useFundSection";
import type { Unavailable } from "@/features/individual-fund/types";

export function useExploreSection<T>(path: string) {
  return useFundSection<T>(async signal => {
    const headers = new Headers();
    const token = getToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    const response = await cachedFetch(`${API_BASE_URL}${path}`, { signal, headers });
    if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
    return response.json() as Promise<T | Unavailable>;
  }, [path]);
}
