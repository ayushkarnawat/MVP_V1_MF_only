import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import * as api from "./api";
import { JournalPage } from "./JournalPage";
import { WORKSPACE, WORTH_NOTING } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";

vi.mock("./NoteEditor", () => ({
  NoteEditor: ({ note }: { note: { title: string } }) => (
    <input data-testid="mf-02-editor-title" value={note.title} readOnly />
  ),
}));
vi.mock("@/components/info/InfoPopover", () => ({
  InfoPopover: ({ children }: { children?: React.ReactNode }) => <>{children}</>,
}));
vi.mock("./api", () => ({
  listNotes: vi.fn(),
  getNote: vi.fn(),
  listTypes: vi.fn(),
  createNote: vi.fn(),
  updateNote: vi.fn(),
  listVersions: vi.fn(),
  createType: vi.fn(),
  restoreVersion: vi.fn(),
  getEventDraft: vi.fn(),
  getWorthNoting: vi.fn(),
  dismissEvent: vi.fn(),
}));

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
  vi.mocked(api.listTypes).mockResolvedValue(structuredClone(WORKSPACE.types));
  vi.mocked(api.getNote).mockResolvedValue(structuredClone(WORKSPACE.selected!));
  vi.mocked(api.getWorthNoting).mockResolvedValue(structuredClone(WORTH_NOTING));
});

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/portfolio/mutual-funds/journal"]}>
      <TestScopeProvider>
        <JournalPage />
      </TestScopeProvider>
    </MemoryRouter>,
  );
}

it("first_visit_shows_notes_and_suggestions", async () => {
  vi.mocked(api.listNotes).mockResolvedValue(structuredClone(WORKSPACE.notes));
  renderPage();

  expect(await screen.findByTestId("mf-02-list-count")).toHaveTextContent("18 notes");
  expect(await screen.findByRole("region", { name: copy.worthNoting })).toBeInTheDocument();
});

it("empty_notes_still_shows_suggestions", async () => {
  vi.mocked(api.listNotes).mockResolvedValue([]);
  renderPage();

  expect(await screen.findByTestId("mf-02-first-visit")).toBeInTheDocument();
  await waitFor(() => expect(api.getWorthNoting).toHaveBeenCalled());
  expect(await screen.findByRole("region", { name: copy.worthNoting })).toBeInTheDocument();
});
