import { API_BASE_URL, ApiError, cachedFetch, invalidateApiCache, parseErrorDetail } from "../../lib/apiClient";
import { getToken } from "../auth/session";
import type { CustomTypeIn, EditorDoc, EditorNode, JournalNote, JournalType, JsonValue, NoteCreate, NoteFilters, NoteLink, NoteListItem, NoteUpdate, NoteVersion, PaletteKey, TypeKey } from "./types";

/*
 * Adapter between the journal API's wire shapes (backend/app/api/journal.py and
 * services/journal/search.py) and the shapes the journal UI renders. The backend names the
 * note document `body_doc` and the snapshot `snapshot`, sends list chips as link objects and
 * returns note types as {builtins, custom, counts}; the UI works with `body_json`,
 * `snapshots`, display-string chips and one flat type list. Every response is normalised
 * here so no component ever sees a wire shape (at mf-rc this crashed the list and opened
 * notes blank, and autosave then overwrote them).
 */

export interface WireLink { kind: string; target_id: string; label?: string | null }
export interface WireNote {
  id: string; type_key: TypeKey; custom_type_id: string | null; title: string; body_doc: EditorDoc;
  note_date: string; tags: string[] | null; pinned: boolean; review_on: string | null;
  snapshot: Record<string, JsonValue> | null; version: number; created_at: string; updated_at: string;
  deleted_at: string | null; links: WireLink[]; from_event_id?: string | null;
}
export interface WireListItem {
  id: string; type_key: TypeKey; custom_type_id: string | null; title: string; excerpt: string; note_date: string;
  tags: string[]; chips: WireLink[]; has_review: boolean; pinned: boolean; links?: WireLink[];
}
interface WireBuiltinType { key: TypeKey; label: string; token: string | null }
export interface WireCustomType { id: string; name: string; colour: PaletteKey; template: EditorDoc | null; archived_at: string | null }
export interface WireTypes { builtins: WireBuiltinType[]; custom: WireCustomType[]; counts: Record<string, number> }

// Mirrors backend services/journal/types.py _HEADINGS: the list endpoint does not send built-in templates.
const BUILTIN_HEADINGS: Partial<Record<TypeKey, string[]>> = {
  fund_note: ["Why I'm holding", "What would change my mind"],
  advisor_ca: ["What we discussed", "What we decided", "Action items"],
};
// Link kinds the backend does not label yet; shown as a readable word instead of a raw id.
const KIND_LABELS: Record<string, string> = {
  scheme: "Fund", member: "Family member", goal: "Goal", folio: "Folio", transaction: "Transaction",
  contact: "Contact", event: "Event",
};

function docText(node: EditorNode | undefined): string {
  if (!node) return "";
  if (node.text) return node.text;
  return (node.content ?? []).map(docText).filter(Boolean).join(" ");
}
function wordCount(text: string): number { return text.trim().split(/\s+/).filter(Boolean).length; }
function readable(link: WireLink): string {
  return link.label || KIND_LABELS[link.kind] || link.kind;
}
/** Display chips: labelled fund links first (so chips[0] is the fund when there is one), no duplicates. */
function chipsFor(links: WireLink[], labels: WireLink[] = []): string[] {
  const named = new Map(labels.filter(l => l.label).map(l => [`${l.kind}:${l.target_id}`, l.label as string]));
  const withLabels = links.map(l => ({ ...l, label: l.label || named.get(`${l.kind}:${l.target_id}`) || null }));
  const isFund = (l: WireLink) => Number(l.kind === "scheme" && !!l.label);
  withLabels.sort((a, b) => isFund(b) - isFund(a));
  return Array.from(new Set(withLabels.map(readable)));
}
function linkOut(link: WireLink): NoteLink {
  return link.label ? { kind: link.kind, target_id: link.target_id, label: link.label } : { kind: link.kind, target_id: link.target_id };
}

export function normaliseNote(wire: WireNote): JournalNote {
  const body = wire.body_doc ?? { type: "doc", content: [{ type: "paragraph" }] };
  const text = docText(body);
  return {
    id: wire.id, type_key: wire.type_key, custom_type_id: wire.custom_type_id ?? null, title: wire.title ?? "",
    excerpt: text.slice(0, 200), note_date: wire.note_date, tags: wire.tags ?? [], chips: chipsFor(wire.links ?? []),
    has_review: wire.review_on != null, pinned: !!wire.pinned, links: (wire.links ?? []).map(linkOut), body_json: body,
    body_text: text, review_on: wire.review_on ?? null, snapshots: wire.snapshot ?? null, version: wire.version,
    word_count: wordCount(text), created_at: wire.created_at, updated_at: wire.updated_at, deleted_at: wire.deleted_at ?? null,
    ...(wire.from_event_id !== undefined ? { from_event_id: wire.from_event_id } : {}),
  };
}
export function normaliseListItem(wire: WireListItem): NoteListItem {
  const labelled = wire.links ?? [];
  return {
    id: wire.id, type_key: wire.type_key, custom_type_id: wire.custom_type_id ?? null, title: wire.title ?? "",
    excerpt: wire.excerpt ?? "", note_date: wire.note_date, tags: wire.tags ?? [],
    chips: chipsFor(wire.chips ?? [], labelled), has_review: !!wire.has_review, pinned: !!wire.pinned,
    links: labelled.map(linkOut),
  };
}
function headingsOf(doc: EditorDoc | null): string[] {
  return (doc?.content ?? []).filter(n => n.type === "heading").map(docText).filter(Boolean);
}
function customType(row: WireCustomType, count = 0): JournalType {
  return { key: "custom", id: row.id, label: row.name, token: "", colour: row.colour ?? null, count,
    headings: headingsOf(row.template), archived_at: row.archived_at ?? null };
}
export function normaliseTypes(wire: WireTypes): JournalType[] {
  const counts = wire.counts ?? {};
  return [
    ...(wire.builtins ?? []).map((t): JournalType => ({ key: t.key, id: null, label: t.label, token: t.token ?? "--ui-text-muted",
      colour: null, count: counts[t.key] ?? 0, headings: BUILTIN_HEADINGS[t.key] ?? [], archived_at: null })),
    ...(wire.custom ?? []).map(row => customType(row, counts[row.id] ?? 0)),
  ];
}
/** Request models forbid unknown keys (a link `label` answers 422), so display-only labels are not sent back. */
function outgoing<T extends { links?: NoteLink[] }>(body: T): T {
  return body.links === undefined ? body : { ...body, links: body.links.map(l => ({ kind: l.kind, target_id: l.target_id })) };
}

async function request(path: string, method = "GET", body?: unknown): Promise<Response> {
  const headers = new Headers();
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (body !== undefined) headers.set("Content-Type", "application/json");
  const response = await cachedFetch(`${API_BASE_URL}/journal${path}`, { method, headers, cache: "no-store", ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
  if (!response.ok) {
    // Journal errors are top-level {code, current?} (no FastAPI `detail`); keep them so the
    // autosave conflict view gets the newer note, normalised like any other note.
    const raw = await response.clone().json().catch(() => null) as { code?: unknown; current?: WireNote } | null;
    if (raw && typeof raw === "object" && typeof raw.code === "string") {
      throw new ApiError(response.status, raw.current ? { ...raw, current: normaliseNote(raw.current) } : raw);
    }
    throw new ApiError(response.status, await parseErrorDetail(response));
  }
  if (method !== "GET") invalidateApiCache();
  return response;
}
const notePath = (id: string) => `/notes/${encodeURIComponent(id)}`;
const asNote = async (response: Promise<Response>) => normaliseNote(await (await response).json() as WireNote);
export async function listNotes(filters: NoteFilters = {}): Promise<NoteListItem[]> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value !== undefined) query.set(key, value);
  const rows = await (await request(`/notes${query.size ? `?${query}` : ""}`)).json() as WireListItem[];
  return rows.map(normaliseListItem);
}
export async function getNote(id: string): Promise<JournalNote> { return asNote(request(notePath(id))); }
export async function createNote(note: NoteCreate): Promise<JournalNote> { return asNote(request("/notes", "POST", outgoing(note))); }
export async function updateNote(id: string, note: NoteUpdate): Promise<JournalNote> { return asNote(request(notePath(id), "PUT", outgoing(note))); }
export async function deleteNote(id: string): Promise<void> { await request(notePath(id), "DELETE"); }
export async function listTypes(): Promise<JournalType[]> { return normaliseTypes(await (await request("/types")).json() as WireTypes); }
export async function createType(type: CustomTypeIn): Promise<JournalType> { return customType(await (await request("/types", "POST", type)).json() as WireCustomType); }
export async function getTemplate(typeKey: string): Promise<EditorDoc> { return (await request(`/templates/${encodeURIComponent(typeKey)}`)).json(); }
export async function listVersions(id: string): Promise<NoteVersion[]> { return (await request(`${notePath(id)}/versions`)).json(); }
export async function restoreVersion(id: string, version: number, expectedVersion: number): Promise<JournalNote> {
  return asNote(request(`${notePath(id)}/versions/${version}/restore`, "POST", { expected_version: expectedVersion }));
}
export async function snoozeReview(id: string): Promise<JournalNote> { return asNote(request(`${notePath(id)}/review/snooze`, "POST", { months: 3 })); }
export async function addFollowUp(id: string): Promise<JournalNote> { return asNote(request(`${notePath(id)}/follow-up`, "POST")); }

// The backend scopes facts to one member when member_id is sent (GET /journal/worth-noting?member_id=).
export async function getWorthNoting(memberId?: string): Promise<import("./types").WorthNotingOut> {
  return (await request(`/worth-noting${memberId ? `?member_id=${encodeURIComponent(memberId)}` : ""}`)).json();
}
export async function dismissEvent(id: string): Promise<void> { await request(`/events/${encodeURIComponent(id)}/dismiss`, "POST"); }
// The backend route is POST /journal/events/{id}/draft; a GET answers 405.
export async function getEventDraft(id: string): Promise<NoteCreate> { return (await request(`/events/${encodeURIComponent(id)}/draft`, "POST")).json(); }
