import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "../../lib/apiClient";
import { getToken } from "../auth/session";
import type { ArnSuggestion, ContactDraft, ContactIn, ContactLinkTarget, ContactOut, EmailDraft, EscalationStep, LookupResult } from "./contactsTypes";

async function request(path: string, options: RequestInit = {}): Promise<Response> {
  const headers = new Headers(options.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body) headers.set("Content-Type", "application/json");
  const response = await cachedFetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  if (options.method && options.method !== "GET") invalidateApiCache();
  return response;
}
function scoped(path: string, memberId?: string | null): string {
  return memberId ? `${path}?member_id=${encodeURIComponent(memberId)}` : path;
}
const contactPath = (id: string) => `/contacts/${encodeURIComponent(id)}`;
export async function listContacts(memberId?: string | null): Promise<ContactOut[]> {
  return (await request(scoped("/contacts", memberId))).json();
}
export async function createContact(contact: ContactIn): Promise<ContactOut> {
  return (await request("/contacts", { method: "POST", body: JSON.stringify(contact) })).json();
}
export async function updateContact(id: string, patch: Partial<ContactIn>): Promise<ContactOut> {
  return (await request(contactPath(id), { method: "PATCH", body: JSON.stringify(patch) })).json();
}
export async function deleteContact(id: string): Promise<void> {
  await request(contactPath(id), { method: "DELETE" });
}
export async function getSuggestions(memberId?: string | null): Promise<ArnSuggestion[]> {
  return (await request(scoped("/contacts/suggestions", memberId))).json();
}
export async function dismissSuggestions(arns: string[]): Promise<void> {
  await request("/contacts/suggestions/dismiss", { method: "POST", body: JSON.stringify({ arns }) });
}
export async function draftFromArn(arn: string): Promise<ContactDraft> {
  return (await request(`/contacts/from-arn/${encodeURIComponent(arn)}`, { method: "POST" })).json();
}
export async function lookupReg(reg: string): Promise<LookupResult> {
  return (await request(`/contacts/lookup?reg=${encodeURIComponent(reg)}`)).json();
}
export async function lookupName(q: string): Promise<LookupResult[]> {
  return (await request(`/contacts/lookup?q=${encodeURIComponent(q)}`)).json();
}
export async function getEmailDraft(id: string): Promise<EmailDraft> {
  return (await request(`${contactPath(id)}/email-draft`)).json();
}
export async function getFundHouses(memberId?: string | null): Promise<EscalationStep[]> {
  return (await request(scoped("/contacts/fund-houses", memberId))).json();
}
export async function listContactLinkTargets(q?: string): Promise<ContactLinkTarget[]> {
  return (await request(`/contacts/link-targets${q ? `?q=${encodeURIComponent(q)}` : ""}`)).json();
}
export async function getContactLinkTarget(id: string): Promise<ContactLinkTarget> {
  return (await request(`/contacts/link-targets/${encodeURIComponent(id)}`)).json();
}
export async function getEscalationDirectory(kind?: string): Promise<EscalationStep[]> {
  return (await request(`/escalation-directory${kind ? `?kind=${encodeURIComponent(kind)}` : ""}`)).json();
}
