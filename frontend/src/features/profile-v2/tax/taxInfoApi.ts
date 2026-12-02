import { getToken } from "@/features/auth/session";
import { API_BASE_URL, ApiError, invalidateApiCache, parseErrorDetail } from "@/lib/apiClient";
import type { TaxInfoResponse, TaxProfileInput, TaxProfileView } from "./taxInfoTypes";

function authHeaders(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function throwIfError(response: Response): Promise<void> {
  if (!response.ok) {
    throw new ApiError(response.status, await parseErrorDetail(response));
  }
}

export async function fetchTaxProfiles(): Promise<TaxInfoResponse> {
  const response = await fetch(`${API_BASE_URL}/tax-profiles`, {
    method: "GET",
    cache: "no-store",
    headers: {
      ...authHeaders(),
    },
  });
  await throwIfError(response);
  return (await response.json()) as TaxInfoResponse;
}

export async function saveTaxProfile(
  memberId: string,
  body: TaxProfileInput,
): Promise<TaxProfileView> {
  const response = await fetch(
    `${API_BASE_URL}/household-members/${encodeURIComponent(memberId)}/tax-profile`,
    {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        ...authHeaders(),
      },
      body: JSON.stringify(body),
    },
  );
  await throwIfError(response);
  invalidateApiCache();
  return (await response.json()) as TaxProfileView;
}
