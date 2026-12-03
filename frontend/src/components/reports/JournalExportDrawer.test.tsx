import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { createReport } from "../../lib/reports/reportsApi";
import { JournalExportDrawer } from "./JournalExportDrawer";

vi.mock("../../lib/reports/reportsApi", () => ({ createReport: vi.fn().mockResolvedValue({ job_id: "journal-job", status: "preparing" }) }));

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
