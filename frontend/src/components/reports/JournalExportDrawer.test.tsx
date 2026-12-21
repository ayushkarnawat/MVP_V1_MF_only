import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { listNotes, listTypes } from "../../features/journal/api";
import type { JournalType, NoteListItem } from "../../features/journal/types";
import { createReport } from "../../lib/reports/reportsApi";
import { JournalExportDrawer } from "./JournalExportDrawer";

vi.mock("../../lib/reports/reportsApi", () => ({ createReport: vi.fn().mockResolvedValue({ job_id: "journal-job", status: "preparing" }) }));
vi.mock("../../features/journal/api", () => ({ listNotes: vi.fn(), listTypes: vi.fn() }));

beforeEach(() => {
  vi.clearAllMocks();
  const type = { id: null, token: "fund", colour: null, count: 1, headings: [], archived_at: null };
  vi.mocked(listTypes).mockResolvedValue([
    { ...type, key: "fund_note", label: "Fund note" },
    { ...type, key: "custom", id: "custom-1", label: "My research" },
  ] satisfies JournalType[]);
  vi.mocked(listNotes).mockResolvedValue([{
    id: "note-1", type_key: "fund_note", custom_type_id: null, title: "Research", excerpt: "",
    note_date: "2026-11-01", tags: ["tax", "review"], chips: [], has_review: false, pinned: false,
    links: [{ kind: "scheme", target_id: "fund-1", label: "Beacon" }, { kind: "scheme", target_id: "fund-2", label: "Crest" }],
  }] satisfies NoteListItem[]);
});

const props = { filter: { type_key: "fund_note", tag: "old-tag", q: "current search" }, viewCount: 18, totalCount: 42, selectedIds: ["note-1"], onClose: vi.fn() };
const layout = { chapter: true, tag_index: true, fund_snapshots: true, versions: false };

it("sends only chosen narrowing filters for all notes, replacing each single choice", async () => {
  render(<JournalExportDrawer open {...props} />);
  await screen.findByRole("option", { name: "My research" });
  fireEvent.click(screen.getByRole("radio", { name: "All 42 notes" }));
  expect(screen.getByRole("radio", { name: "All 42 notes" })).toBeChecked();
  expect(screen.getByRole("radio", { name: "The 18 notes in your current view" })).not.toBeChecked();
  expect(screen.getByRole("radio", { name: "The 1 notes you selected" })).not.toBeChecked();
  for (const [name, first, last] of [
    ["Type", "builtin:fund_note", "custom:custom-1"],
    ["Tags", "tax", "review"],
    ["Funds", "scheme:fund-1", "scheme:fund-2"],
  ]) {
    const select = screen.getByRole("combobox", { name });
    expect(select).not.toHaveAttribute("multiple");
    fireEvent.change(select, { target: { value: first } });
    fireEvent.change(select, { target: { value: last } });
    expect(select).toHaveValue(last);
  }
  fireEvent.change(screen.getByLabelText("Dates from"), { target: { value: "2026-10-01" } });
  fireEvent.change(screen.getByLabelText("Dates to"), { target: { value: "2026-11-30" } });
  fireEvent.click(screen.getByRole("button", { name: "Create PDF" }));
  await waitFor(() => expect(createReport).toHaveBeenCalledExactlyOnceWith("journal", {
    which: "all", note_ids: [], ...layout,
    filter: { custom_type_id: "custom-1", tag: "review", link: { kind: "scheme", target_id: "fund-2" }, date_from: "2026-10-01", date_to: "2026-11-30" },
  }));
});

it("omits cleared and untouched filters when exporting selected notes", async () => {
  render(<JournalExportDrawer open {...props} />);
  await screen.findByRole("option", { name: "My research" });
  fireEvent.click(screen.getByRole("radio", { name: "The 1 notes you selected" }));
  fireEvent.change(screen.getByRole("combobox", { name: "Tags" }), { target: { value: "tax" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Tags" }), { target: { value: "" } });
  fireEvent.change(screen.getByLabelText("Dates to"), { target: { value: "2026-11-30" } });
  fireEvent.click(screen.getByRole("button", { name: "Create PDF" }));
  await waitFor(() => expect(createReport).toHaveBeenCalledExactlyOnceWith("journal", {
    which: "selected", note_ids: ["note-1"], filter: { date_to: "2026-11-30" }, ...layout,
  }));
});

it.each([
  [{ custom_type_id: "old-custom", tag: "tax" }, "builtin:fund_note", { type_key: "fund_note", tag: "tax" }],
  [{ type_key: "fund_note", tag: "tax" }, "custom:custom-1", { custom_type_id: "custom-1", tag: "tax" }],
])("replaces the current view's conflicting type filter (%s)", async (filter, choice, expected) => {
  render(<JournalExportDrawer open {...props} filter={filter} />);
  await screen.findByRole("option", { name: "My research" });
  fireEvent.change(screen.getByRole("combobox", { name: "Type" }), { target: { value: choice } });
  fireEvent.click(screen.getByRole("button", { name: "Create PDF" }));
  await waitFor(() => expect(createReport).toHaveBeenCalledExactlyOnceWith("journal", {
    which: "view", note_ids: [], filter: expected, ...layout,
  }));
});

it("hides the notes-and-pages estimate for any active narrowing filter and restores it when cleared", async () => {
  render(<JournalExportDrawer open {...props} />);
  await screen.findByRole("option", { name: "My research" });
  const size = "18 notes · about 11 pages";
  expect(screen.getByText(size)).toBeVisible();
  for (const [label, value] of [
    ["Type", "builtin:fund_note"], ["Tags", "tax"], ["Funds", "scheme:fund-1"],
    ["Dates from", "2026-10-01"], ["Dates to", "2026-11-30"],
  ]) {
    const input = screen.getByLabelText(label);
    fireEvent.change(input, { target: { value } });
    expect(screen.queryByText(size)).not.toBeInTheDocument();
    fireEvent.change(input, { target: { value: "" } });
    expect(screen.getByText(size)).toBeVisible();
  }
});

it("RX8 exports the current 18-note view with its filter and chosen layout", async () => {
  const view18 = { filter: { type_key: "fund_note", tag: "tax" }, viewCount: 18, totalCount: 42, selectedIds: ["note-1", "note-2", "note-3"] };
  render(<JournalExportDrawer open {...view18} onClose={vi.fn()} onCreated={vi.fn()} />);
  expect(screen.getByTestId("mf-rp-journal-drawer")).toHaveAttribute("role", "dialog");
  expect(screen.getByRole("radio", { name: "The 18 notes in your current view" })).toBeChecked();
  expect(screen.getByRole("radio", { name: "The 3 notes you selected" })).not.toBeChecked();
  expect(screen.getByRole("radio", { name: "All 42 notes" })).not.toBeChecked();
  fireEvent.click(screen.getByRole("button", { name: "Create PDF" }));
  await waitFor(() => expect(createReport).toHaveBeenCalledExactlyOnceWith("journal", {
    which: "view", filter: { type_key: "fund_note", tag: "tax" }, note_ids: [], chapter: true, tag_index: true, fund_snapshots: true, versions: false,
  }));
});

it("keeps the drawer open with the existing failed-report wording after a create failure", async () => {
  vi.mocked(createReport).mockRejectedValueOnce(new Error("unavailable"));
  render(<JournalExportDrawer open {...props} />);
  fireEvent.click(screen.getByRole("button", { name: "Create PDF" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("We couldn't make this report. Try again.");
  expect(screen.getByTestId("mf-rp-journal-drawer")).toBeInTheDocument();
});
