import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { RunNowDialog } from "./RunNowDialog";
import { runNowConflict, runNowDryRun } from "./fixtures";
import { jobsCopy as copy } from "./jobsCopy";
import { runNow, RunConflictError } from "./jobsApi";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(fixture = runNowDryRun, onClose: () => void = () => {}, onQueued: (id: number) => void = () => {}) {
  return render(<RunNowDialog job={fixture.job} parameters={fixture.parameters} onClose={onClose} onQueued={onQueued} />);
}
it("requires a reason, shows dry run only when supported and exposes only typed parameters", () => {
  const view = show();
  expect(screen.getByRole("dialog")).toHaveAttribute("data-testid", "mf-ad-runnow-dialog");
  expect(screen.getByTestId("mf-ad-runnow-reason")).toBeRequired();
  expect(screen.getByTestId("mf-ad-runnow-submit")).toHaveAttribute("aria-disabled", "true");
  expect(screen.getByTestId("mf-ad-runnow-dry")).toBeChecked();
  expect(screen.getByRole("spinbutton", { name: copy.NEW_batchSize })).toHaveAttribute("min", "1");
  expect(screen.getByRole("spinbutton", { name: copy.NEW_batchSize })).toHaveAttribute("max", "10");
  expect(screen.getByRole("checkbox", { name: copy.NEW_notify })).toBeVisible();
  expect(screen.getByRole("combobox", { name: copy.NEW_source })).toBeVisible();
  expect(screen.queryByRole("textbox", { name: /command|argv/i })).not.toBeInTheDocument();
  view.unmount(); show({ ...runNowDryRun, job: { ...runNowDryRun.job, has_dry_run: false } });
  expect(screen.queryByTestId("mf-ad-runnow-dry")).not.toBeInTheDocument();
});
it("submits typed allowed parameters and queues the run", async () => {
  let submitted: unknown;
  let queued: number | undefined;
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => {
    if (path !== "/admin/api/jobs/fixture-job/run") throw new Error("Unexpected endpoint");
    submitted = JSON.parse(String(init.body));
    return new Response(JSON.stringify({ execution_id: 73 }), { status: 202 });
  });
  show(runNowDryRun, () => {}, id => { queued = id; });
  fireEvent.change(screen.getByTestId("mf-ad-runnow-reason"), { target: { value: "Synthetic QA run" } });
  fireEvent.change(screen.getByRole("spinbutton", { name: copy.NEW_batchSize }), { target: { value: "3" } });
  fireEvent.click(screen.getByRole("checkbox", { name: copy.NEW_notify }));
  fireEvent.change(screen.getByRole("combobox", { name: copy.NEW_source }), { target: { value: "beacon" } });
  fireEvent.click(screen.getByTestId("mf-ad-runnow-submit"));
  await waitFor(() => expect(queued).toBe(73));
  expect(submitted).toEqual({ params: { batch_size: 3, notify: true, source: "beacon" }, dry_run: true, reason: "Synthetic QA run" });
});
it("blank reasons and out-of-range parameters cannot submit", () => {
  let requests = 0;
  vi.stubGlobal("fetch", async () => { requests++; return new Response(null, { status: 204 }); });
  show();
  fireEvent.change(screen.getByTestId("mf-ad-runnow-reason"), { target: { value: "   " } });
  fireEvent.click(screen.getByTestId("mf-ad-runnow-submit"));
  expect(requests).toBe(0);
  fireEvent.change(screen.getByTestId("mf-ad-runnow-reason"), { target: { value: "Synthetic QA run" } });
  fireEvent.change(screen.getByRole("spinbutton", { name: copy.NEW_batchSize }), { target: { value: "11" } });
  fireEvent.click(screen.getByTestId("mf-ad-runnow-submit"));
  expect(requests).toBe(0);
});
it("409 shows already running and does not close the dialog", async () => {
  let closed = false;
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ detail: "already_running" }), { status: runNowConflict.status }));
  show(runNowDryRun, () => { closed = true; });
  fireEvent.change(screen.getByTestId("mf-ad-runnow-reason"), { target: { value: "Synthetic QA run" } });
  fireEvent.click(screen.getByTestId("mf-ad-runnow-submit"));
  expect(await screen.findByRole("alert")).toHaveTextContent(copy.NEW_alreadyRunning);
  expect(screen.getByRole("dialog")).toBeVisible();
  expect(closed).toBe(false);
});
it("Escape closes the dialog and Tab keeps focus inside", () => {
  let closed = false;
  show(runNowDryRun, () => { closed = true; });
  const submit = screen.getByTestId("mf-ad-runnow-submit");
  fireEvent.change(screen.getByTestId("mf-ad-runnow-reason"), { target: { value: "Synthetic QA run" } });
  submit.focus(); fireEvent.keyDown(submit, { key: "Tab" });
  expect(screen.getByRole("dialog")).toContainElement(document.activeElement as HTMLElement);
  expect(submit).not.toHaveFocus();
  fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });
  expect(closed).toBe(true);
});
it("runNow maps the wire response and conflict to the frontend contract", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ execution_id: 73 }), { status: 202 }));
  await expect(runNow("fixture-job", { params: {}, dryRun: false, reason: "Synthetic QA run" })).resolves.toEqual({ executionId: 73 });
  vi.stubGlobal("fetch", async () => new Response(null, { status: 409 }));
  await expect(runNow("fixture-job", { params: {}, dryRun: false, reason: "Synthetic QA run" })).rejects.toBeInstanceOf(RunConflictError);
});
