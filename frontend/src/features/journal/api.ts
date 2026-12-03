import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "../../lib/apiClient";
import { getToken } from "../auth/session";
import type { CustomTypeIn, EditorDoc, JournalNote, JournalType, NoteCreate, NoteFilters, NoteListItem, NoteUpdate, NoteVersion } from "./types";
async function request(path: string, method = "GET", body?: unknown): Promise<Response> {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (body !== undefined) headers.set("Content-Type", "application/json");
  const response = await cachedFetch(`${API_BASE_URL}/journal${path}`, { method, headers, cache: "no-store", ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
  if (!response.ok) throw new ApiError(response.status, await parseErrorDetail(response));
  if (method !== "GET") invalidateApiCache();
  return response;
}
const notePath = (id: string) => `/notes/${encodeURIComponent(id)}`;
export async function listNotes(filters: NoteFilters = {}): Promise<NoteListItem[]> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value !== undefined) query.set(key, value);
  return (await request(`/notes${query.size ? `?${query}` : ""}`)).json();
}
export async function getNote(id: string): Promise<JournalNote> { return (await request(notePath(id))).json(); }
export async function createNote(note: NoteCreate): Promise<JournalNote> { return (await request("/notes", "POST", note)).json(); }
export async function updateNote(id: string, note: NoteUpdate): Promise<JournalNote> { return (await request(notePath(id), "PUT", note)).json(); }
export async function deleteNote(id: string): Promise<void> { await request(notePath(id), "DELETE"); }
export async function listTypes(): Promise<JournalType[]> { return (await request("/types")).json(); }
export async function createType(type: CustomTypeIn): Promise<JournalType> { return (await request("/types", "POST", type)).json(); }
export async function getTemplate(typeKey: string): Promise<EditorDoc> { return (await request(`/templates/${encodeURIComponent(typeKey)}`)).json(); }
export async function listVersions(id: string): Promise<NoteVersion[]> { return (await request(`${notePath(id)}/versions`)).json(); }
export async function restoreVersion(id: string, version: number, expectedVersion: number): Promise<JournalNote> {
  return (await request(`${notePath(id)}/versions/${version}/restore`, "POST", { expected_version: expectedVersion })).json();
}
export async function snoozeReview(id: string): Promise<JournalNote> { return (await request(`${notePath(id)}/review/snooze`, "POST", { months: 3 })).json(); }
export async function addFollowUp(id: string): Promise<JournalNote> { return (await request(`${notePath(id)}/follow-up`, "POST")).json(); }

export async function getWorthNoting(): Promise<import("./types").WorthNotingOut> { return (await request("/worth-noting")).json(); }
export async function dismissEvent(id: string): Promise<void> { await request(`/events/${encodeURIComponent(id)}/dismiss`, "POST"); }
export async function getEventDraft(id: string): Promise<NoteCreate> { return (await request(`/events/${encodeURIComponent(id)}/draft`)).json(); }
