import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import * as api from "./api";
import { JournalPage } from "./JournalPage";
import { WORKSPACE, REVIEW_DUE, SEARCH, FIRST_VISIT, DRAFT_OVERLAP, OVERLAP_ROW } from "./fixtures";
import { NoteDrawer } from "./NoteDrawer";
import type { JournalNote } from "./types";
import { openNote } from "@/lib/journal/noteIntent";
import { journalCopy as copy } from "./journalCopy";
vi.mock("./api", () => ({ listNotes: vi.fn(), getNote: vi.fn(), listTypes: vi.fn(), createNote: vi.fn(), updateNote: vi.fn(), listVersions: vi.fn(), createType: vi.fn(), snoozeReview: vi.fn(), addFollowUp: vi.fn(), getEventDraft: vi.fn(), getWorthNoting: vi.fn(), dismissEvent: vi.fn() }));
beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  vi.mocked(api.listNotes).mockResolvedValue(structuredClone(WORKSPACE.notes));
  vi.mocked(api.getNote).mockResolvedValue(structuredClone(WORKSPACE.selected!));
  vi.mocked(api.listTypes).mockResolvedValue(structuredClone(WORKSPACE.types));
  // Worth noting has its own tests (JournalPage.worthNoting.test.tsx); keep the strip out of these.
  vi.mocked(api.getWorthNoting).mockResolvedValue({ total: 0, items: [] });
});
afterEach(() => { vi.useRealTimers(); });
function page() { return render(<MemoryRouter><TestScopeProvider><JournalPage /></TestScopeProvider></MemoryRouter>); }
it("workspace has 18 notes, the first selected note, all type counts and the 148-word footer", async () => {
  page();
  expect(await screen.findByTestId("mf-02-list-count")).toHaveTextContent("18 notes");
  expect(screen.getAllByTestId("mf-02-list-item")[0]).toHaveAttribute("aria-current", "true");
  expect(await screen.findByTestId("mf-02-footer")).toHaveTextContent("148 words · Markdown shortcuts on");
  expect(screen.getByRole("heading", { name: "Journal" })).toBeInTheDocument();
  expect(screen.getByText(copy.subtitle)).toBeInTheDocument();
  for (const type of WORKSPACE.types) {
    const nav = screen.getByTestId(`mf-02-nav-type-${type.key === "custom" ? type.id : type.key}`);
    expect(nav).toHaveTextContent(type.label);
    expect(within(nav).getByText(String(type.count), { exact: true })).toBeInTheDocument();
  }
  expect(screen.getByTestId("mf-02-nav-all")).toHaveTextContent("18");
  expect(screen.getByTestId("mf-02-nav-pinned")).toHaveTextContent("3");
  expect(screen.getByTestId("mf-02-nav-review-due")).toHaveTextContent("2");
  expect(screen.getAllByTestId("mf-02-tag").map(tag => tag.textContent)).toEqual(["#tax", "#review", "#sip", "#emergency", "#education"]);
  expect(screen.getByText(copy.standardLine)).toBeInTheDocument();
  expect(screen.getByTestId("mf-02-new-note")).toHaveTextContent("New note");
  for (const button of screen.getAllByRole("button")) {
    expect(button).toHaveAttribute("data-clickable");
    expect(button.getAttribute("data-effect")).toBeTruthy();
  }
});
it("Ctrl K focuses search; N opens an unsaved note only outside editable controls", async () => {
  page();
  await screen.findByTestId("mf-02-footer");
  fireEvent.keyDown(document, { key: "k", ctrlKey: true });
  expect(screen.getByTestId("mf-02-search")).toHaveFocus();
  fireEvent.keyDown(screen.getByTestId("mf-02-search"), { key: "n" });
  expect(screen.getByTestId("mf-02-editor-title")).toHaveValue(WORKSPACE.selected!.title);
  screen.getByTestId("mf-02-search").blur();
  fireEvent.keyDown(document.body, { key: "n" });
  await waitFor(() => expect(screen.getByTestId("mf-02-editor-title")).toHaveValue(""));
  expect(api.createNote).not.toHaveBeenCalled();
});
it("search tax requests server results and shows the state-12 count and highlights", async () => {
  page();
  await screen.findByTestId("mf-02-list-count");
  vi.mocked(api.listNotes).mockResolvedValue(structuredClone(SEARCH.notes));
  fireEvent.change(screen.getByTestId("mf-02-search"), { target: { value: "tax" } });
  await waitFor(() => expect(api.listNotes).toHaveBeenLastCalledWith(expect.objectContaining({ q: "tax" })));
  await waitFor(() => expect(screen.getByTestId("mf-02-list-count")).toHaveTextContent('2 results for "tax"'));
  expect(screen.getAllByTestId("mf-02-list-item").map(item => within(item).getByRole("heading").textContent)).toEqual(SEARCH.notes.map(note => note.title));
  expect(screen.getAllByTestId("mf-02-list-item").some(item => item.querySelector("mark") !== null)).toBe(true);
});
it("Review due opens state 10 and preserves the two review actions", async () => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date(REVIEW_DUE.today));
  try {
    vi.mocked(api.listNotes).mockResolvedValue(structuredClone(REVIEW_DUE.notes));
    page();
    await act(() => vi.advanceTimersByTimeAsync(0));
    fireEvent.click(screen.getByTestId("mf-02-nav-review-due"));
    await act(() => vi.advanceTimersByTimeAsync(0));
    expect(screen.getByTestId("mf-02-list-count")).toHaveTextContent("2 notes to review");
    expect(screen.getByTestId("mf-02-review-banner")).toHaveTextContent("Review date reached (02 Jan 2027).");
    expect(screen.getByTestId("mf-02-review-banner")).toHaveTextContent("Since this note, Alpha Flexi Cap NAV is +19.1% and its category average +16.4%. How did the decision play out?");
    expect(screen.getByTestId("mf-02-review-follow-up")).toHaveTextContent("Add follow-up");
    expect(screen.getByTestId("mf-02-review-snooze")).toHaveTextContent("Snooze 3 months");
  } finally { vi.useRealTimers(); }
});
it("an empty journal shows the first visit rather than an empty saved draft", async () => {
  vi.mocked(api.listNotes).mockResolvedValue(FIRST_VISIT.notes);
  page();
  expect(await screen.findByTestId("mf-02-first-visit")).toHaveTextContent("Write down why, not just what");
  expect(api.createNote).not.toHaveBeenCalled();
});

const suggestionEventId = "00000000-0000-4000-8000-000000000123";
async function openSuggestion() {
  vi.mocked(api.listNotes).mockResolvedValue([]);
  vi.mocked(api.getEventDraft).mockResolvedValue({ ...structuredClone(DRAFT_OVERLAP), from_event_id: suggestionEventId });
  render(<MemoryRouter initialEntries={["/portfolio/mutual-funds/journal"]}><TestScopeProvider><JournalPage /><NoteDrawer /></TestScopeProvider></MemoryRouter>);
  await screen.findByTestId("mf-02-first-visit");
  // Suggestions can arrive with only an event ID; the facts must come from the server.
  act(() => { openNote({ ...OVERLAP_ROW, factsBlock: undefined, source: "suggestion", eventId: suggestionEventId }); });
  await screen.findByTestId("mf-02-facts");
}

it("state 3 displays suggestion facts in the editor pane and discards without creating", async () => {
  await openSuggestion();
  expect(screen.queryByTestId("mf-02-drawer")).not.toBeInTheDocument();
  expect(screen.getByTestId("mf-02-draft-banner")).toHaveTextContent("Draft · from a suggestion");
  expect(screen.getByText("Not saved until you write something")).toBeInTheDocument();
  const facts = screen.getByTestId("mf-02-facts");
  for (const text of ["FACTS, FILLED IN FOR YOU", "Fund disclosures, Jul–Nov 2026", "Month", "Jul", "Aug", "Sep", "Oct", "Nov", "Common holdings", "38%", "41%", "45%", "49%", "52%", "Biggest shared stocks: HDFC Bank, ICICI Bank, Infosys, Reliance Industries."]) expect(facts).toHaveTextContent(text);
  expect(screen.getByTestId("mf-02-editor-title")).toHaveValue(DRAFT_OVERLAP.title);
  expect(screen.getByTestId("mf-02-draft-save")).toHaveTextContent("Save note");
  fireEvent.click(screen.getByTestId("mf-02-draft-discard"));
  expect(screen.queryByTestId("mf-02-draft-banner")).not.toBeInTheDocument();
  expect(screen.queryByTestId("mf-02-drawer")).not.toBeInTheDocument();
  expect(api.createNote).not.toHaveBeenCalled();
  expect(api.updateNote).not.toHaveBeenCalled();
});

it("never autosaves a suggestion draft, even after edits and the debounce interval", async () => {
  await openSuggestion();
  vi.useFakeTimers();
  await act(() => vi.advanceTimersByTimeAsync(5000));
  fireEvent.change(screen.getByTestId("mf-02-editor-title"), { target: { value: "My overlap review" } });
  fireEvent.change(screen.getByRole("textbox", { name: copy.myTake }), { target: { value: "Keep both for now" } });
  fireEvent.change(screen.getByRole("textbox", { name: copy.actionPlaceholder }), { target: { value: "Review next month" } });
  await act(() => vi.advanceTimersByTimeAsync(5000));
  expect(api.createNote).not.toHaveBeenCalled();
  expect(api.updateNote).not.toHaveBeenCalled();
  expect(screen.getByText("Not saved until you write something")).toBeInTheDocument();
  fireEvent.click(screen.getByTestId("mf-02-draft-discard"));
  await act(() => vi.advanceTimersByTimeAsync(5000));
  expect(api.createNote).not.toHaveBeenCalled();
  expect(api.updateNote).not.toHaveBeenCalled();
});

it("Save note creates the suggestion once with its event ID, facts, take and action", async () => {
  await openSuggestion();
  let finishSave!: (note: JournalNote) => void;
  vi.mocked(api.createNote).mockImplementation(() => new Promise(resolve => { finishSave = resolve; }));
  fireEvent.change(screen.getByTestId("mf-02-editor-title"), { target: { value: "My overlap review" } });
  fireEvent.change(screen.getByRole("textbox", { name: copy.myTake }), { target: { value: "Keep both for now" } });
  fireEvent.change(screen.getByRole("textbox", { name: copy.actionPlaceholder }), { target: { value: "Review next month" } });
  fireEvent.click(screen.getByRole("checkbox", { name: copy.whatIllDo }));
  const save = screen.getByTestId("mf-02-draft-save");
  fireEvent.click(save);
  expect(save).toBeDisabled();
  fireEvent.click(save);
  expect(api.createNote).toHaveBeenCalledTimes(1);
  const payload = vi.mocked(api.createNote).mock.calls[0][0];
  expect(payload).toEqual({
    member_id: null, type_key: DRAFT_OVERLAP.type_key, custom_type_id: null,
    title: "My overlap review", note_date: DRAFT_OVERLAP.note_date, tags: DRAFT_OVERLAP.tags,
    links: DRAFT_OVERLAP.links, review_on: null, from_event_id: suggestionEventId,
    body_doc: { type: "doc", content: [
      DRAFT_OVERLAP.body_doc.content![0],
      { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: copy.myTake }] },
      { type: "paragraph", content: [{ type: "text", text: "Keep both for now" }] },
      { type: "heading", attrs: { level: 2 }, content: [{ type: "text", text: copy.whatIllDo }] },
      { type: "taskList", content: [{ type: "taskItem", attrs: { checked: true }, content: [{ type: "paragraph", content: [{ type: "text", text: "Review next month" }] }] }] },
    ] },
  });
  await act(async () => { finishSave({ ...structuredClone(WORKSPACE.selected!), id: "saved-suggestion", title: payload.title, body_json: payload.body_doc, from_event_id: null }); });
  expect(screen.queryByTestId("mf-02-draft-save")).not.toBeInTheDocument();
  vi.useFakeTimers();
  await act(() => vi.advanceTimersByTimeAsync(5000));
  expect(api.createNote).toHaveBeenCalledTimes(1);
  expect(api.updateNote).not.toHaveBeenCalled();
});
