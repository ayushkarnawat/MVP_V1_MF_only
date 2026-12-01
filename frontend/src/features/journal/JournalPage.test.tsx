import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "@/shell/testing";
import * as api from "./api";
import { JournalPage } from "./JournalPage";
import { WORKSPACE, REVIEW_DUE, SEARCH, FIRST_VISIT } from "./fixtures";
import { journalCopy as copy } from "./journalCopy";
vi.mock("./api", () => ({ listNotes: vi.fn(), getNote: vi.fn(), listTypes: vi.fn(), createNote: vi.fn(), updateNote: vi.fn(), listVersions: vi.fn(), createType: vi.fn(), snoozeReview: vi.fn(), addFollowUp: vi.fn() }));
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.listNotes).mockResolvedValue(structuredClone(WORKSPACE.notes));
  vi.mocked(api.getNote).mockResolvedValue(structuredClone(WORKSPACE.selected!));
  vi.mocked(api.listTypes).mockResolvedValue(structuredClone(WORKSPACE.types));
});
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
