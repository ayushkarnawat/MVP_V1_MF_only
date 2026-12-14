import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { beforeEach, expect, it, vi } from "vitest";
import { TestScopeProvider } from "../../shell/testing";
import { JournalPage } from "./JournalPage";
import { WORKSPACE } from "./fixtures";
import * as api from "./api";
import { createReport } from "../../lib/reports/reportsApi";
const job = vi.hoisted(() => ({ start: vi.fn(), cancel: vi.fn(), downloadAgain: vi.fn(), stage: "choose", progress: {}, saved: null }));
vi.mock("../../lib/reports/useReportJob", () => ({ useReportJob: () => job }));
vi.mock("../../lib/reports/reportsApi", () => ({ createReport: vi.fn() }));
vi.mock("./api", () => ({ listNotes: vi.fn(), listTypes: vi.fn(), getNote: vi.fn(), getWorthNoting: vi.fn(async () => ({ total: 0, items: [] })) }));
// The Mutual Funds frame's date strip imports InfoPopover (@radix-ui/react-popover), absent from the check mirror.
vi.mock("../../components/info/InfoPopover", () => ({ InfoPopover: () => null }));
vi.mock("./JournalWorkspace", () => ({ JournalWorkspace: ({ onQueryChange }: { onQueryChange: (query: string) => void }) => <button onClick={() => onQueryChange("tax")}>Search tax</button> }));
beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(api.listNotes).mockResolvedValue(WORKSPACE.notes);
  vi.mocked(api.listTypes).mockResolvedValue(WORKSPACE.types);
  vi.mocked(api.getNote).mockResolvedValue(WORKSPACE.selected!);
  vi.mocked(createReport).mockResolvedValue({ job_id: "j", status: "preparing" });
});
it("exports the current view filter and follows the returned job without creating a second report", async () => {
  render(<MemoryRouter><TestScopeProvider><JournalPage /></TestScopeProvider></MemoryRouter>);
  fireEvent.click(await screen.findByText("Search tax"));
  await waitFor(() => expect(api.listNotes).toHaveBeenLastCalledWith(expect.objectContaining({ q: "tax" })));
  fireEvent.click(screen.getByRole("button", { name: "Export notes" }));
  expect(await screen.findByTestId("mf-rp-journal-drawer")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Create PDF" }));
  await waitFor(() => expect(createReport).toHaveBeenCalledWith("journal", expect.objectContaining({ which: "view", filter: expect.objectContaining({ q: "tax" }) })));
  expect(job.start).toHaveBeenCalledWith("journal", {}, { job_id: "j", status: "preparing" });
});
it("passes the selected saved note to the export drawer", async () => {
  render(<MemoryRouter><TestScopeProvider><JournalPage /></TestScopeProvider></MemoryRouter>);
  await screen.findByText("Search tax"); await waitFor(() => expect(api.getNote).toHaveBeenCalled());
  fireEvent.click(screen.getByRole("button", { name: "Export notes" }));
  fireEvent.click(await screen.findByRole("radio", { name: "The 1 notes you selected" }));
  fireEvent.click(screen.getByRole("button", { name: "Create PDF" }));
  await waitFor(() => expect(createReport).toHaveBeenCalledWith("journal", expect.objectContaining({ which: "selected", note_ids: [WORKSPACE.selected!.id] })));
});

it("keeps the displayed view and exported view in the same member scope", async () => {
  render(<MemoryRouter><TestScopeProvider scope={{ memberId: "m", viewMode: "member" }}><JournalPage /></TestScopeProvider></MemoryRouter>);
  await screen.findByText("Search tax");
  expect(api.listNotes).toHaveBeenCalledWith(expect.objectContaining({ member_id: "m" }));
});

it("counts All notes across the account, matching the report server's all option", async () => {
  vi.mocked(api.listNotes).mockResolvedValueOnce(WORKSPACE.notes.slice(0, 1));
  render(<MemoryRouter><TestScopeProvider scope={{ memberId: "m", viewMode: "member" }}><JournalPage /></TestScopeProvider></MemoryRouter>);
  await screen.findByText("Search tax");
  fireEvent.click(screen.getByRole("button", { name: "Export notes" }));
  expect(await screen.findByRole("radio", { name: `All ${WORKSPACE.notes.length} notes` })).toBeInTheDocument();
});
