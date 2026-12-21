export type JsonValue = string | number | boolean | null | JsonValue[] | { [key: string]: JsonValue };
export interface EditorMark { type: string; attrs?: Record<string, JsonValue> }
export interface EditorNode { type: string; text?: string; attrs?: Record<string, JsonValue>; marks?: EditorMark[]; content?: EditorNode[] }
export interface EditorDoc extends EditorNode { type: "doc" }
export type BuiltinTypeKey = "fund_note" | "goal" | "life_event" | "market_view" | "advisor_ca" | "idea_watchlist" | "lesson" | "free_note";
export type TypeKey = BuiltinTypeKey | "custom";
export type JournalView = "all" | "pinned" | "review_due" | "trash";
export type PaletteKey = "violet" | "sky" | "amber" | "pink" | "teal" | "slate";
export interface NoteLink { kind: string; target_id: string; label?: string }
export interface NoteListItem {
  id: string; type_key: TypeKey; custom_type_id: string | null; title: string; excerpt: string;
  note_date: string; tags: string[]; chips: string[]; has_review: boolean; pinned: boolean;
  links: NoteLink[];
}
export interface JournalNote extends NoteListItem {
  body_json: EditorDoc; body_text: string; links: NoteLink[]; review_on: string | null;
  snapshots: Record<string, JsonValue> | null; version: number; word_count: number;
  created_at: string; updated_at: string; deleted_at: string | null;
  from_event_id?: string | null;
}
export interface NoteCreate {
  member_id: string | null; type_key: TypeKey; custom_type_id?: string | null; title: string; body_doc: EditorDoc;
  links: NoteLink[]; snapshot?: Record<string, JsonValue> | null; note_date?: string;
  tags?: string[]; review_on?: string | null; from_event_id?: string | null;
}
export type NoteChanges = Partial<Pick<NoteCreate, "type_key" | "custom_type_id" | "title" | "body_doc" | "links" | "note_date" | "tags" | "review_on">> & { pinned?: boolean };
export type NoteUpdate = NoteChanges & { expected_version: number };
export interface JournalType {
  key: TypeKey; id: string | null; label: string; token: string; colour: PaletteKey | null;
  count: number; headings: string[]; archived_at: string | null;
}
export interface CustomTypeIn { name: string; colour: PaletteKey; headings: string[] }
export interface NoteFilters {
  q?: string; view?: JournalView; type_key?: TypeKey; custom_type_id?: string; tag?: string;
  link?: string; member_id?: string; date_from?: string; date_to?: string;
}
export interface NoteVersion { note_id: string; version: number; title: string; body_json: EditorDoc; saved_at: string; label?: string }
export interface JournalFixture {
  notes: NoteListItem[]; selected: JournalNote | null; types: JournalType[]; tags: string[];
  counts: { all: number; pinned: number; review_due: number }; today: string;
}
export type SaveState = "saved" | "pending" | "saving" | "offline" | "conflict" | "error";
export interface ImportJournalSummary { member_id: string; first_import: boolean; count: number; kinds: string[] }

export interface WorthNotingItem { event_id: string; kind: string; label: string; text: string; source_label: string; occurred_on: string }
export interface WorthNotingOut { total: number; items: WorthNotingItem[] }
export interface MentionItem { kind: "scheme" | "member" | "contact"; target_id: string; label: string }
export interface TimelineEvent { id: string; occurred_on: string; text: string; from_history: boolean }
