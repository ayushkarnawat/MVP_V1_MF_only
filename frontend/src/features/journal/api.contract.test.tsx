/*
 * Contract test: the REAL journal API adapter (./api, not mocked) fed with the backend's
 * exact wire shapes, through to what the UI renders. Every other journal test mocks ./api
 * with UI-shaped fixtures, which is how the mf-rc shape mismatches (blank notes, list crash,
 * types crash) went unseen. Keys mirror backend/app/api/journal.py `_note` / `_type_out`,
 * services/journal/search.py `NoteListItem`, and backend/tests/api/test_journal_wire_shapes.py.
 */
import { render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import { ApiError } from "../../lib/apiClient";
import * as api from "./api";
import { JournalPage } from "./JournalPage";
import type { EditorNode, JournalNote } from "./types";

// The check mirror has no @tiptap packages, so the editor is replaced by a stand-in that
// reads exactly the props the real NoteEditor seeds itself from (`content: note.body_json`
// at NoteEditor.tsx ~307, the title input from `note.title`). Everything else is real:
// JournalPage state, the list, the nav and the API adapter.
// The Mutual Funds frame's date strip imports InfoPopover (@radix-ui/react-popover), absent from the check mirror.
vi.mock("@/components/info/InfoPopover", () => ({ InfoPopover: () => null }));
vi.mock("./NoteEditor", () => {
  const text = (node?: EditorNode): string => node?.text ?? (node?.content ?? []).map(text).join(" ");
  return {
    NoteEditor: ({ note }: { note: JournalNote }) => (
      <div>
        <input data-testid="mf-02-editor-title" value={note.title} readOnly />
        <div role="textbox" aria-label="Note body">{text(note.body_json)}</div>
      </div>
    ),
  };
});

const NOTE_KEYS = ["id", "user_id", "type_key", "custom_type_id", "title", "body_doc", "note_date", "tags", "pinned",
  "review_on", "snapshot", "version", "created_at", "updated_at", "deleted_at", "links"];
const LIST_KEYS = ["id", "type_key", "custom_type_id", "title", "excerpt", "note_date", "tags", "chips", "has_review", "pinned", "links"];

const doc = (text: string) => ({ type: "doc", content: [{ type: "paragraph", content: [{ type: "text", text }] }] });
const wireNote = (id: string, title: string, text: string) => ({
  id, user_id: "u1", type_key: "fund_note", custom_type_id: null, title, body_doc: doc(text), note_date: "2026-11-02",
  tags: ["review"], pinned: false, review_on: null, snapshot: { nav: "512.40" }, version: 2,
  created_at: "2026-11-02T10:00:00Z", updated_at: "2026-11-02T10:00:00Z", deleted_at: null,
  links: [{ kind: "member", target_id: "m1" }, { kind: "scheme", target_id: "s1", label: "Alpha Flexi Cap" }],
});
const wireRow = (id: string, title: string) => ({
  id, type_key: "fund_note", custom_type_id: null, title, excerpt: "My view", note_date: "2026-11-02", tags: ["review"],
  chips: [{ kind: "member", target_id: "m1" }, { kind: "scheme", target_id: "s1" }], has_review: false, pinned: false,
  links: [{ kind: "scheme", target_id: "s1", label: "Alpha Flexi Cap" }],
});
const BUILTINS = [["fund_note", "Fund note", "--c3"], ["goal", "Goal", "--c1"], ["life_event", "Life event", "--c7"],
  ["market_view", "Market view", "--c6"], ["advisor_ca", "Advisor / CA", "--c4"], ["idea_watchlist", "Idea / watchlist", "--c2"],
  ["lesson", "Lesson learnt", "--c5"], ["free_note", "Free note", null]].map(([key, label, token]) => ({ key, label, token }));
const customRow = { id: "t1", name: "Insurance", colour: "pink", archived_at: null,
  template: { type: "doc", content: [{ type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: "Review" }] }, { type: "paragraph" }] } };
const WIRE_TYPES = { builtins: BUILTINS, custom: [customRow], counts: { fund_note: 2, goal: 0, life_event: 0, market_view: 0, advisor_ca: 0, idea_watchlist: 0, lesson: 0, free_note: 0, t1: 0 } };
const NOTES: Record<string, ReturnType<typeof wireNote>> = {
  n1: wireNote("n1", "Why Alpha", "My view on Alpha"),
  n2: wireNote("n2", "Second note", "Another view"),
};

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
let fetchMock: ReturnType<typeof vi.fn>;
function backend(url: string, init: RequestInit = {}): Response {
  const path = new URL(url, "http://x").pathname.replace(/^.*\/journal/, "");
  const method = (init.method ?? "GET").toUpperCase();
  if (path === "/types" && method === "GET") return json(WIRE_TYPES);
  if (path === "/worth-noting" && method === "GET") return json({ total: 0, items: [] });
  if (path === "/notes" && method === "GET") return json([wireRow("n1", "Why Alpha"), wireRow("n2", "Second note")]);
  const note = /^\/notes\/([^/]+)$/.exec(path);
  if (note && method === "GET") return NOTES[note[1]] ? json(NOTES[note[1]]) : json({ detail: "Not found" }, 404);
  if (note && method === "PUT") return json({ ...NOTES[note[1]], version: 3 });
  return json({ detail: "unexpected " + method + " " + path }, 500);
}
beforeEach(() => {
  localStorage.clear();
  fetchMock = vi.fn(async (url: string, init?: RequestInit) => backend(url, init));
  vi.stubGlobal("fetch", fetchMock);
});
afterEach(() => { vi.unstubAllGlobals(); });
const page = (entry = "/portfolio/mutual-funds/journal") =>
  render(<MemoryRouter initialEntries={[entry]}><TestScopeProvider><JournalPage /></TestScopeProvider></MemoryRouter>);
const calls = (method: string, pathPart: string) => fetchMock.mock.calls.filter(([url, init]) =>
  String(url).includes(pathPart) && ((init as RequestInit | undefined)?.method ?? "GET").toUpperCase() === method);

it("fixtures carry exactly the backend's keys", () => {
  expect(Object.keys(NOTES.n1).sort()).toEqual([...NOTE_KEYS].sort());
  expect(Object.keys(wireRow("n1", "x")).sort()).toEqual([...LIST_KEYS].sort());
});

it("an opened note shows its stored body, the list renders link chips and types render from {builtins, custom, counts}", async () => {
  page();
  const editor = await screen.findByRole("textbox", { name: "Note body" });
  await waitFor(() => expect(editor).toHaveTextContent("My view on Alpha"));
  expect(screen.getByTestId("mf-02-editor-title")).toHaveValue("Why Alpha");
  const first = screen.getAllByTestId("mf-02-list-item")[0];
  expect(first).toHaveTextContent("Alpha Flexi Cap");
  expect(first).toHaveTextContent("Family member");
  const fundNav = screen.getByTestId("mf-02-nav-type-fund_note");
  expect(fundNav).toHaveTextContent("Fund note");
  expect(within(fundNav).getByText("2", { exact: true })).toBeInTheDocument();
  expect(screen.getByTestId("mf-02-nav-type-t1")).toHaveTextContent("Insurance");
  // Opening a note must never autosave over it (mf-rc saved the blank editor back).
  await new Promise(resolve => setTimeout(resolve, 1300));
  for (const [, init] of calls("PUT", "/journal/notes/")) {
    expect(JSON.stringify(JSON.parse(String((init as RequestInit).body)).body_doc ?? doc("My view on Alpha"))).toContain("My view on Alpha");
  }
});

it("?note=<id> (What-If's Save to journal link) opens that note instead of the newest", async () => {
  page("/portfolio/mutual-funds/journal?note=n2");
  await waitFor(() => expect(screen.getByTestId("mf-02-editor-title")).toHaveValue("Second note"));
  expect(calls("GET", "/journal/notes/n2")).toHaveLength(1);
  expect(calls("GET", "/journal/notes/n1")).toHaveLength(0);
});

it("a ?note= link to a missing note falls back to the newest note", async () => {
  page("/portfolio/mutual-funds/journal?note=gone");
  await waitFor(() => expect(screen.getByTestId("mf-02-editor-title")).toHaveValue("Why Alpha"));
});

it("getNote maps body_doc to body_json and snapshot to snapshots, with derived list fields", async () => {
  const note = await api.getNote("n1");
  expect(note.body_json).toEqual(doc("My view on Alpha"));
  expect(note.snapshots).toEqual({ nav: "512.40" });
  expect(note.chips).toEqual(["Alpha Flexi Cap", "Family member"]);
  expect(note.word_count).toBe(4);
  expect(note.has_review).toBe(false);
  expect(note).not.toHaveProperty("body_doc");
  expect(note).not.toHaveProperty("user_id");
});

it("updateNote sends body_doc and label-free links (the request model forbids extra keys) and normalises the reply", async () => {
  const saved = await api.updateNote("n1", { expected_version: 2, body_doc: { type: "doc", content: [] },
    links: [{ kind: "scheme", target_id: "s1", label: "Alpha Flexi Cap" }] });
  const sent = JSON.parse(String((calls("PUT", "/journal/notes/n1")[0][1] as RequestInit).body));
  expect(sent).toEqual({ expected_version: 2, body_doc: { type: "doc", content: [] }, links: [{ kind: "scheme", target_id: "s1" }] });
  expect(saved.version).toBe(3);
  expect(saved.body_json).toEqual(doc("My view on Alpha"));
});

it("a stale save keeps the newer note, normalised, for the conflict view", async () => {
  fetchMock.mockImplementationOnce(async () => json({ code: "stale", current: NOTES.n2 }, 409));
  const error = await api.updateNote("n1", { expected_version: 1, title: "x" }).catch(e => e);
  expect(error).toBeInstanceOf(ApiError);
  expect(error.status).toBe(409);
  expect(error.payload.code).toBe("stale");
  expect(error.payload.current.body_json).toEqual(doc("Another view"));
});

it("listTypes flattens builtins and custom types; createType adapts the created row", async () => {
  const types = await api.listTypes();
  expect(types).toHaveLength(9);
  expect(types[0]).toEqual({ key: "fund_note", id: null, label: "Fund note", token: "--c3", colour: null, count: 2,
    headings: ["Why I'm holding", "What would change my mind"], archived_at: null });
  expect(types.find(t => t.key === "free_note")?.token).toBe("--ui-text-muted");
  expect(types[8]).toEqual({ key: "custom", id: "t1", label: "Insurance", token: "", colour: "pink", count: 0, headings: ["Review"], archived_at: null });
  fetchMock.mockImplementationOnce(async () => json({ ...customRow, id: "t2", name: "Cover", colour: "teal" }, 201));
  expect(await api.createType({ name: "Cover", colour: "teal", headings: ["Review"] })).toEqual(
    { key: "custom", id: "t2", label: "Cover", token: "", colour: "teal", count: 0, headings: ["Review"], archived_at: null });
});

it("listNotes maps link-object chips to display strings, fund names first", async () => {
  const [row] = await api.listNotes();
  expect(row.chips).toEqual(["Alpha Flexi Cap", "Family member"]);
  expect(row.links).toEqual([{ kind: "scheme", target_id: "s1", label: "Alpha Flexi Cap" }]);
});

it("an event draft is requested with POST, as the backend route is defined", async () => {
  fetchMock.mockImplementationOnce(async () => json({ title: "t", type_key: "fund_note", member_id: null, links: [], body_doc: doc("x"), from_event_id: "e1" }));
  await api.getEventDraft("e1");
  expect((fetchMock.mock.calls[0][1] as RequestInit).method).toBe("POST");
});
