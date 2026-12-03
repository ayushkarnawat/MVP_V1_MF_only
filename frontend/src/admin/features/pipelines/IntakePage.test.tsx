import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { IntakePage } from "./IntakePage";
import { intakeDryRun, intakeNeedsChoice, pipelinesOps, pipelinesSupport, PIPELINES_NOW } from "./fixtures";
import { pipelinesCopy as copy } from "./pipelinesCopy";
import { commitIntake, undoIntake } from "./pipelinesApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(data = intakeDryRun, me = pipelinesOps) { return render(<MemoryRouter><IntakePage initialData={data} me={me} nowIso={PIPELINES_NOW} /></MemoryRouter>); }
it("state 6 shows the file cards, dry-run tiles, comparison rows and undo copy", () => {
  show();
  for (const text of [copy.intakeSubtitle, copy.rejectFile, copy.commit, ...copy.intakeSegments, copy.dropMore, copy.fileHint, copy.previewTitle, copy.detected, copy.change, copy.commitNote, copy.undoNote]) expect(screen.getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
  expect(screen.getAllByTestId("mf-ad-pipelines-intake-file")).toHaveLength(3);
  for (const file of intakeDryRun.files) for (const text of [file.name, file.label, file.status_label]) expect(screen.getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
  for (const text of [...copy.tileLabels, ...copy.tileNotes, "61", "2", "1", "0", "ICICI Prudential", "November 2026"]) expect(screen.getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
  for (const head of copy.previewHeaders) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  for (const row of intakeDryRun.rows) for (const text of [row.scheme, row.before, row.after, row.change].filter(Boolean)) expect(screen.getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
  expect(screen.getByTestId("mf-ad-pipelines-commit")).not.toHaveAttribute("aria-disabled", "true");
});
it("commit waits for Dry run OK and cannot submit while a choice is needed", () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); show(intakeNeedsChoice);
  const commit = screen.getByTestId("mf-ad-pipelines-commit"); expect(commit).toHaveAttribute("aria-disabled", "true"); fireEvent.click(commit); expect(fetch).not.toHaveBeenCalled();
});
it("Support cannot commit, reject, upload or undo", () => {
  show({ ...intakeDryRun, status: "committed", committed_at: "2026-11-29T09:12:00+05:30" }, pipelinesSupport);
  for (const id of ["mf-ad-pipelines-commit", "mf-ad-pipelines-undo", "mf-ad-pipelines-drop"]) expect(screen.queryByTestId(id)).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: copy.rejectFile })).not.toBeInTheDocument();
});
it("a dry-run-approved intake posts commit only after a reason", async () => {
  const requests: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { requests.push({ path, body: JSON.parse(String(init.body)) }); return new Response(JSON.stringify({ ...intakeDryRun, status: "committed", committed_at: PIPELINES_NOW })); });
  show(); fireEvent.click(screen.getByTestId("mf-ad-pipelines-commit"));
  const confirm = screen.getByRole("button", { name: copy.NEW_confirm }); fireEvent.click(confirm); expect(requests).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Preview checked" } }); fireEvent.click(confirm);
  await waitFor(() => expect(requests).toEqual([{ path: "/admin/api/pipelines/intake/intake-icici/commit", body: { reason: "Preview checked" } }]));
});
it("undo is refused past 30 days and gateway errors propagate", async () => {
  show({ ...intakeDryRun, status: "committed", committed_at: "2026-10-30T09:12:00+05:30" });
  const undo = screen.queryByTestId("mf-ad-pipelines-undo"); if (undo) expect(undo).toHaveAttribute("aria-disabled", "true");
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ detail: "undo_window_closed" }), { status: 409 }));
  await expect(undoIntake("intake-icici", "Checked")).rejects.toThrow("Admin request failed (409)");
  vi.stubGlobal("fetch", async () => new Response(null, { status: 404 })); await expect(commitIntake("intake-icici", "Checked")).rejects.toThrow("Admin request failed (404)");
});
