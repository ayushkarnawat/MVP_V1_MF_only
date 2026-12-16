import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import type { ScopeValue } from "@/shell/scope/scopeTypes";
import * as api from "./api";
import { JournalPage } from "./JournalPage";
import { DRAFT_OVERLAP, WORKSPACE, WORTH_NOTING } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";
import type { JournalNote } from "./types";

// The check mirror has no @tiptap packages and no @radix-ui/react-popover (pulled in by the
// Mutual Funds frame's date strip). Both are replaced by stand-ins; the editor stand-in shows
// the draft banner exactly when the real NoteEditor does (isSuggestionDraft = Boolean(note.from_event_id)).
vi.mock("./NoteEditor", () => ({
  NoteEditor: ({ note }: { note: JournalNote }) => (
    <div>
      <input data-testid="mf-02-editor-title" value={note.title} readOnly />
      {note.from_event_id ? <span data-testid="mf-02-draft-banner">Draft · from a suggestion</span> : null}
    </div>
  ),
}));
vi.mock("@/components/info/InfoPopover", () => ({ InfoPopover: ({ children }: { children?: React.ReactNode }) => <>{children}</> }));
vi.mock("./api", () => ({
  listNotes: vi.fn(), getNote: vi.fn(), listTypes: vi.fn(), createNote: vi.fn(), updateNote: vi.fn(), listVersions: vi.fn(),
  createType: vi.fn(), restoreVersion: vi.fn(), getEventDraft: vi.fn(), getWorthNoting: vi.fn(), dismissEvent: vi.fn(),
}));

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  vi.mocked(api.listNotes).mockResolvedValue(structuredClone(WORKSPACE.notes));
  vi.mocked(api.getNote).mockResolvedValue(structuredClone(WORKSPACE.selected!));
  vi.mocked(api.listTypes).mockResolvedValue(structuredClone(WORKSPACE.types));
  vi.mocked(api.getWorthNoting).mockResolvedValue(structuredClone(WORTH_NOTING));
  vi.mocked(api.dismissEvent).mockResolvedValue();
  vi.mocked(api.getEventDraft).mockResolvedValue(structuredClone(DRAFT_OVERLAP));
});

function page(scope: Partial<ScopeValue> = {}) {
  return render(<MemoryRouter initialEntries={["/portfolio/mutual-funds/journal"]}><TestScopeProvider scope={scope}><JournalPage /></TestScopeProvider></MemoryRouter>);
}

it("opens inside the Mutual Funds frame with the Journal tab current and the export action kept", async () => {
  page();
  await screen.findByTestId("mf-02-list-count");
  const nav = screen.getByRole("navigation", { name: "Mutual Funds sections" });
  const current = within(nav).getByText("Journal", { selector: "[aria-current='page']" });
  expect(current).toHaveAttribute("aria-current", "page");
  expect(nav.querySelectorAll("[aria-current='page']")).toHaveLength(1);
  expect(screen.getByRole("heading", { name: "Journal" })).toBeInTheDocument();
  expect(screen.getByText(copy.subtitle)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Export notes" })).toBeInTheDocument();
  for (const button of screen.getAllByRole("button")) {
    expect(button).toHaveAttribute("data-clickable");
    expect(button.getAttribute("data-effect")).toBeTruthy();
  }
});

it("shows the Worth noting strip above the workspace when there are facts", async () => {
  page();
  const strip = await screen.findByRole("region", { name: copy.worthNoting });
  expect(within(strip).getAllByTestId("mf-02-wn-card")).toHaveLength(4);
  expect(within(strip).getByText(copy.worthNotingSubtitle)).toBeInTheDocument();
  // Family view sends no member scope.
  expect(api.getWorthNoting).toHaveBeenCalledWith(undefined);
  const list = await screen.findByTestId("mf-02-list-count");
  expect(strip.compareDocumentPosition(list) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});

it("hides the strip when there are no facts", async () => {
  vi.mocked(api.getWorthNoting).mockResolvedValue({ total: 0, items: [] });
  page();
  await screen.findByTestId("mf-02-list-count");
  await waitFor(() => expect(api.getWorthNoting).toHaveBeenCalled());
  expect(screen.queryByRole("region", { name: copy.worthNoting })).not.toBeInTheDocument();
});

it("shows the strip on the first visit", async () => {
  vi.mocked(api.listNotes).mockResolvedValue([]);
  page();
  await screen.findByTestId("mf-02-first-visit");
  await waitFor(() => expect(api.getWorthNoting).toHaveBeenCalled());
  expect(await screen.findByRole("region", { name: copy.worthNoting })).toBeInTheDocument();
});

it("hides the strip when the request fails", async () => {
  vi.mocked(api.getWorthNoting).mockRejectedValue(new Error("offline"));
  page();
  await screen.findByTestId("mf-02-list-count");
  await waitFor(() => expect(api.getWorthNoting).toHaveBeenCalled());
  expect(screen.queryByRole("region", { name: copy.worthNoting })).not.toBeInTheDocument();
});

it("Note this opens the pre-filled suggestion draft", async () => {
  page();
  const strip = await screen.findByRole("region", { name: copy.worthNoting });
  await waitFor(() => expect(screen.getByTestId("mf-02-editor-title")).toHaveValue(WORKSPACE.selected!.title));
  fireEvent.click(within(strip).getAllByTestId("mf-02-wn-note")[0]);
  await waitFor(() => expect(api.getEventDraft).toHaveBeenCalledWith("overlap-event"));
  expect(await screen.findByTestId("mf-02-draft-banner")).toHaveTextContent("Draft · from a suggestion");
  expect(screen.getByTestId("mf-02-editor-title")).toHaveValue(DRAFT_OVERLAP.title);
  expect(api.createNote).not.toHaveBeenCalled();
});

it("sends the selected member as member_id", async () => {
  page({ members: [{ id: "m1", name: "Rahul" }, { id: "m2", name: "Asha" }], viewMode: "member", memberId: "m1" });
  await screen.findByRole("region", { name: copy.worthNoting });
  expect(api.getWorthNoting).toHaveBeenCalledWith("m1");
});

it("dismiss removes the card, and the strip goes when the last card goes", async () => {
  vi.mocked(api.getWorthNoting).mockResolvedValue({ total: 2, items: structuredClone(WORTH_NOTING.items.slice(0, 2)) });
  page();
  const strip = await screen.findByRole("region", { name: copy.worthNoting });
  fireEvent.click(within(within(strip).getAllByTestId("mf-02-wn-card")[0]).getByTestId("mf-02-wn-dismiss"));
  await waitFor(() => expect(api.dismissEvent).toHaveBeenCalledWith("overlap-event"));
  await waitFor(() => expect(screen.getAllByTestId("mf-02-wn-card")).toHaveLength(1));
  expect(screen.queryByText(WORTH_NOTING.items[0].text)).not.toBeInTheDocument();
  fireEvent.click(screen.getByTestId("mf-02-wn-dismiss"));
  await waitFor(() => expect(screen.queryByRole("region", { name: copy.worthNoting })).not.toBeInTheDocument());
});
