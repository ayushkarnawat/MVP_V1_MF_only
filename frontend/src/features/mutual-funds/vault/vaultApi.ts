import { API_BASE_URL, ApiError, cachedFetch, parseErrorDetail } from "../../../lib/apiClient";
import { getToken } from "../../auth/session";
import type { VaultRequestSubmission } from "./vaultTypes";
import type {
  VaultDocumentOut, UploadReadingOut, VaultUploadIn, VaultStorageOut, VaultByFolioOut,
  VaultRequestPlanOut, VaultRequestOut, VaultInboxOut, VaultInboxItemOut, VaultInboxWhyOut, VaultPasswordOut,
} from "./vaultApiTypes";

async function vaultFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await cachedFetch(`${API_BASE_URL}${path}`, {
    cache: "no-store",
    ...options,
    headers,
  });
  if (!res.ok) {
    const detail = await parseErrorDetail(res);
    throw new ApiError(res.status, detail);
  }
  return res;
}

export async function createVaultMember(name: string, relationship: string): Promise<{ id: string }> {
  const response = await vaultFetch("/household-members", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, relationship, relationship_other_label: null }),
  });
  return response.json();
}

export async function listVaultDocuments(
  filters: { member_id?: string; view?: "all" | "uploaded" | "created"; kind?: string; fund?: string; year?: number; q?: string } = {},
  signal?: AbortSignal,
): Promise<VaultDocumentOut[]> {
  const params = new URLSearchParams();
  if (filters.member_id) params.set("member_id", filters.member_id);
  if (filters.view) params.set("view", filters.view);
  if (filters.kind) params.set("kind", filters.kind);
  if (filters.fund) params.set("fund", filters.fund);
  if (filters.year !== undefined) params.set("year", String(filters.year));
  if (filters.q) params.set("q", filters.q);
  const qs = params.toString();
  const res = await vaultFetch(`/vault/documents${qs ? `?${qs}` : ""}`, { signal });
  return (await res.json()) as VaultDocumentOut[];
}

export async function getVaultDocumentFile(id: string, download = false): Promise<Blob> {
  const res = await vaultFetch(`/vault/documents/${encodeURIComponent(id)}/file?download=${download ? "1" : "0"}`, {
    cache: "no-store",
  });
  return res.blob();
}

export async function readVaultUpload(file: File, password?: string): Promise<UploadReadingOut> {
  const form = new FormData();
  form.append("file", file);
  if (password !== undefined) form.append("password", password);
  const res = await vaultFetch("/vault/upload/read", { method: "POST", body: form });
  return (await res.json()) as UploadReadingOut;
}

export async function uploadVaultDocument(submission: VaultUploadIn): Promise<VaultDocumentOut> {
  const form = new FormData();
  form.append("file", submission.file);
  form.append("kind", submission.kind);
  form.append("member_id", submission.member_id);
  if (submission.folio_id) form.append("folio_id", submission.folio_id);
  form.append("title", submission.title);
  if (submission.period_from) form.append("period_from", submission.period_from);
  if (submission.period_to) form.append("period_to", submission.period_to);
  if (submission.password !== undefined) form.append("password", submission.password);
  form.append("remember", String(submission.remember ?? false));
  const res = await vaultFetch("/vault/upload", { method: "POST", body: form });
  return (await res.json()) as VaultDocumentOut;
}

export async function unlockVaultDocument(
  id: string,
  payload: { password: string; remember: boolean },
): Promise<VaultDocumentOut> {
  const res = await vaultFetch(`/vault/documents/${encodeURIComponent(id)}/unlock`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return (await res.json()) as VaultDocumentOut;
}

export async function assignVaultDocument(id: string, memberId: string, folioId?: string): Promise<VaultDocumentOut> {
  const res = await vaultFetch(`/vault/documents/${encodeURIComponent(id)}/assign`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ member_id: memberId, ...(folioId ? { folio_id: folioId } : {}) }),
  });
  return (await res.json()) as VaultDocumentOut;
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

export async function getVaultStorage(signal?: AbortSignal): Promise<VaultStorageOut> {
  const res = await vaultFetch("/vault/storage", { signal });
  return (await res.json()) as VaultStorageOut;
}

export async function getVaultByFolio(memberId?: string, signal?: AbortSignal): Promise<VaultByFolioOut> {
  const params = memberId ? `?${new URLSearchParams({ member_id: memberId })}` : "";
  const res = await vaultFetch(`/vault/by-folio${params}`, { signal });
  return res.json();
}

export async function postVaultConsent(type: "vault_storing" | "vault_forwarding", version: string): Promise<void> {
  await vaultFetch("/vault/consent", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ document_type: type, document_version: version }),
  });
}

export async function getVaultRequestPlan(memberId: string, folioId?: string): Promise<VaultRequestPlanOut> {
  const params = new URLSearchParams({ member_id: memberId });
  if (folioId) params.set("folio_id", folioId);
  const res = await vaultFetch(`/vault/request-plan?${params.toString()}`);
  return (await res.json()) as VaultRequestPlanOut;
}

export async function createVaultRequest(submission: VaultRequestSubmission): Promise<VaultRequestOut> {
  const res = await vaultFetch("/vault/requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(submission),
  });
  return (await res.json()) as VaultRequestOut;
}

export async function cancelVaultRequest(requestId: string): Promise<void> {
  await vaultFetch(`/vault/requests/${encodeURIComponent(requestId)}`, { method: "DELETE" });
}

export async function listOpenVaultRequests(signal?: AbortSignal): Promise<VaultRequestOut[]> {
  const res = await vaultFetch("/vault/requests?open=1", { signal });
  return (await res.json()) as VaultRequestOut[];
}

export async function getVaultInbox(signal?: AbortSignal): Promise<VaultInboxOut> {
  const res = await vaultFetch("/vault/inbox", { signal, cache: "no-store" });
  return res.json();
}

export async function ensureVaultInbox(payload: { accepting?: boolean; notify_attention?: boolean } = {}): Promise<VaultInboxOut> {
  const res = await vaultFetch("/vault/inbox", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  return res.json();
}

export async function updateVaultInbox(payload: {
  accepting?: boolean;
  notify_attention?: boolean;
}): Promise<VaultInboxOut> {
  const res = await vaultFetch("/vault/inbox", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return res.json();
}

export async function rotateVaultInbox(): Promise<VaultInboxOut> {
  const res = await vaultFetch("/vault/inbox/rotate", { method: "POST" });
  return res.json();
}

export async function getInboxItemWhy(itemId: string): Promise<VaultInboxWhyOut> {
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

export async function listVaultPasswords(signal?: AbortSignal): Promise<VaultPasswordOut[]> {
  const res = await vaultFetch("/vault/passwords", { signal });
  return (await res.json()) as VaultPasswordOut[];
}

export async function deleteVaultPassword(passwordId: string): Promise<void> {
  await vaultFetch(`/vault/passwords/${encodeURIComponent(passwordId)}`, { method: "DELETE" });
}

export async function unlockVaultInboxItem(id: string, payload: { password: string; remember: boolean }): Promise<VaultInboxItemOut> {
  const res = await vaultFetch(`/vault/inbox/items/${encodeURIComponent(id)}/unlock`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
  });
  return res.json();
}
export async function assignVaultInboxItem(id: string, memberId: string, folioId?: string): Promise<VaultDocumentOut> {
  const res = await vaultFetch(`/vault/inbox/items/${encodeURIComponent(id)}/assign`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ member_id: memberId, ...(folioId ? { folio_id: folioId } : {}) }),
  });
  return res.json();
}

export interface VaultConsentOut {
  document_type: "vault_storing" | "vault_forwarding"; document_version: string; content: string; accepted: boolean;
}
export async function getVaultConsents(type?: "vault_storing" | "vault_forwarding", signal?: AbortSignal): Promise<VaultConsentOut[]> {
  const res = await vaultFetch(`/vault/consents${type ? `?document_type=${type}` : ""}`, { signal, cache: "no-store" });
  return res.json();
}

export interface VaultConsentStatusOut {
  storing: "given" | "withdrawn" | "none";
  forwarding: "given" | "withdrawn" | "none";
  withdrawn_at: string | null;
  /** Set while the user's own storing withdrawal is in its 30-day grace and documents are still kept. */
  delete_after: string | null;
  documents_left: number;
  /** Held after a head-of-family change until the new head agrees to the Vault notice again. */
  on_hold: boolean;
}
export async function getVaultConsentStatus(signal?: AbortSignal): Promise<VaultConsentStatusOut> {
  const res = await vaultFetch("/vault/consent/status", { signal, cache: "no-store" });
  return res.json();
}
export async function withdrawVaultConsent(type: "vault_storing" | "vault_forwarding", deleteNow: boolean): Promise<VaultConsentStatusOut> {
  const res = await vaultFetch("/vault/consent/withdraw", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ document_type: type, delete_now: deleteNow }),
  });
  return res.json();
}
export async function deleteVaultDocumentsNow(): Promise<{ deleted: number }> {
  const res = await vaultFetch("/vault/consent/delete-now", { method: "POST" });
  return res.json();
}
