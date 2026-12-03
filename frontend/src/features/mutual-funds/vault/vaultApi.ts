import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "../../../lib/apiClient";
import { getToken } from "../../auth/session";
import type {
  VaultDocument,
  VaultFilters,
  VaultFolio,
  VaultPageData,
  VaultRequest,
  VaultRequestPlan,
  VaultRequestSubmission,
  VaultStorage,
  VaultUploadFile,
  VaultUploadSubmission,
  VaultView,
} from "./vaultTypes";

async function vaultFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await cachedFetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });
  if (!res.ok) {
    const detail = await parseErrorDetail(res);
    throw new ApiError(res.status, detail);
  }
  return res;
}

export async function listVaultDocuments(
  filters: Partial<VaultFilters> & { view?: VaultView } = {},
  signal?: AbortSignal,
): Promise<VaultDocument[]> {
  const params = new URLSearchParams();
  if (filters.member && filters.member !== "all") params.set("member_id", filters.member);
  if (filters.view) params.set("view", filters.view);
  if (filters.type && filters.type !== "all") params.set("kind", filters.type);
  if (filters.fund && filters.fund !== "all") params.set("fund", filters.fund);
  if (filters.year && filters.year !== "all") params.set("year", filters.year);
  if (filters.q) params.set("q", filters.q);
  const qs = params.toString();
  const res = await vaultFetch(`/vault/documents${qs ? `?${qs}` : ""}`, { signal });
  return (await res.json()) as VaultDocument[];
}

export async function getVaultDocumentFile(id: string, download = false): Promise<Blob> {
  const res = await vaultFetch(`/vault/documents/${encodeURIComponent(id)}/file?download=${download ? "1" : "0"}`, {
    cache: "no-store",
  });
  return res.blob();
}

export async function readVaultUpload(file: File, password?: string): Promise<VaultUploadFile> {
  const form = new FormData();
  form.append("file", file);
  if (password !== undefined) form.append("password", password);
  const res = await vaultFetch("/vault/upload/read", { method: "POST", body: form });
  return (await res.json()) as VaultUploadFile;
}

export async function uploadVaultDocument(submission: VaultUploadSubmission): Promise<VaultDocument> {
  const form = new FormData();
  form.append("file", submission.file);
  form.append("kind", submission.kind);
  form.append("member_id", submission.member_id);
  if (submission.folio_id) form.append("folio_id", submission.folio_id);
  form.append("title", submission.title);
  form.append("period", submission.period);
  if (submission.password !== undefined) form.append("password", submission.password);
  form.append("remember", String(submission.remember));
  const res = await vaultFetch("/vault/upload", { method: "POST", body: form });
  return (await res.json()) as VaultDocument;
}

export async function unlockVaultDocument(
  id: string,
  payload: { password: string; remember: boolean },
): Promise<VaultDocument> {
  const res = await vaultFetch(`/vault/documents/${encodeURIComponent(id)}/unlock`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return (await res.json()) as VaultDocument;
}

export async function assignVaultDocument(id: string, memberId: string): Promise<VaultDocument> {
  const res = await vaultFetch(`/vault/documents/${encodeURIComponent(id)}/assign`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ member_id: memberId }),
  });
  return (await res.json()) as VaultDocument;
}

export async function deleteVaultDocument(id: string): Promise<void> {
  await vaultFetch(`/vault/documents/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function deleteVaultDocuments(ids: string[]): Promise<{ deleted: number }> {
  const res = await vaultFetch("/vault/documents/delete", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids }),
  });
  return (await res.json()) as { deleted: number };
}

export async function getVaultStorage(signal?: AbortSignal): Promise<VaultStorage> {
  const res = await vaultFetch("/vault/storage", { signal });
  return (await res.json()) as VaultStorage;
}

export async function getVaultByFolio(
  signal?: AbortSignal,
): Promise<{ folios: VaultFolio[]; counts: VaultPageData["counts"] }> {
  const res = await vaultFetch("/vault/by-folio", { signal });
  return (await res.json()) as { folios: VaultFolio[]; counts: VaultPageData["counts"] };
}

export async function postVaultConsent(type: "vault_storing" | "vault_forwarding"): Promise<void> {
  await vaultFetch("/vault/consent", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ consent_type: type }),
  });
}

export async function getVaultRequestPlan(memberId: string, folioId?: string): Promise<VaultRequestPlan> {
  const params = new URLSearchParams({ member_id: memberId });
  if (folioId) params.set("folio_id", folioId);
  const res = await vaultFetch(`/vault/request-plan?${params.toString()}`);
  return (await res.json()) as VaultRequestPlan;
}

export async function createVaultRequest(submission: VaultRequestSubmission): Promise<VaultRequest> {
  const res = await vaultFetch("/vault/requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(submission),
  });
  return (await res.json()) as VaultRequest;
}

export async function cancelVaultRequest(requestId: string): Promise<void> {
  await vaultFetch(`/vault/requests/${encodeURIComponent(requestId)}`, { method: "DELETE" });
}

export async function listOpenVaultRequests(signal?: AbortSignal): Promise<VaultRequest[]> {
  const res = await vaultFetch("/vault/requests?open=1", { signal });
  return (await res.json()) as VaultRequest[];
}

export async function getVaultInbox(signal?: AbortSignal): Promise<unknown> {
  const res = await vaultFetch("/vault/inbox", { signal, cache: "no-store" });
  return res.json();
}

export async function ensureVaultInbox(): Promise<unknown> {
  const res = await vaultFetch("/vault/inbox", { method: "POST" });
  return res.json();
}

export async function updateVaultInbox(payload: {
  accepting?: boolean;
  notify_attention?: boolean;
}): Promise<unknown> {
  const res = await vaultFetch("/vault/inbox", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return res.json();
}

export async function rotateVaultInbox(): Promise<unknown> {
  const res = await vaultFetch("/vault/inbox/rotate", { method: "POST" });
  return res.json();
}

export async function getInboxItemWhy(itemId: string): Promise<unknown> {
  const res = await vaultFetch(`/vault/inbox/items/${encodeURIComponent(itemId)}/why`);
  return res.json();
}

export async function getHeldCasFile(itemId: string): Promise<File> {
  const res = await vaultFetch(`/vault/inbox/items/${encodeURIComponent(itemId)}/cas-file`, {
    cache: "no-store",
  });
  const blob = await res.blob();
  return new File([blob], `CAS_${itemId}.pdf`, { type: blob.type || "application/pdf" });
}

export async function dismissInboxItem(itemId: string): Promise<void> {
  await vaultFetch(`/vault/inbox/items/${encodeURIComponent(itemId)}/dismiss`, { method: "POST" });
}

export async function listVaultPasswords(signal?: AbortSignal): Promise<unknown[]> {
  const res = await vaultFetch("/vault/passwords", { signal });
  return (await res.json()) as unknown[];
}

export async function deleteVaultPassword(passwordId: string): Promise<void> {
  await vaultFetch(`/vault/passwords/${encodeURIComponent(passwordId)}`, { method: "DELETE" });
}
