import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { ResultsPage } from "./ResultsPage";
import { resultsOps, resultsRunning, resultsStuck, resultsSupport, RESULTS_NOW } from "./fixtures";
import { resultsCopy as copy } from "./resultsCopy";
import { fetchResults, rebuildResults, releaseStuck, toResultsData, type WireResults } from "./resultsApi";
import wireResultsJson from "../../fixtures/wire/admin_results.json";
const wireResults = wireResultsJson as unknown as WireResults;
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(data = resultsRunning, me = resultsOps) { return render(<MemoryRouter><ResultsPage initialData={data} me={me} nowIso={RESULTS_NOW} /></MemoryRouter>); }
it("running rebuild exposes accessible progress and the supplied counts", () => {
  show(); expect(screen.getByRole("heading", { name: copy.NEW_title })).toBeVisible(); expect(screen.getByText(copy.NEW_subtitle)).toBeVisible();
  const progress = screen.getByTestId("mf-ad-results-progress"); expect(progress).toHaveAttribute("role", "progressbar");
  expect(progress).toHaveAccessibleName(copy.NEW_progress); expect(progress).toHaveAttribute("aria-valuenow", "28"); expect(progress).toHaveAttribute("aria-valuemin", "0"); expect(progress).toHaveAttribute("aria-valuemax", "100");
  for (const text of [copy.NEW_done, copy.NEW_failed, copy.NEW_skipped, copy.NEW_running]) expect(screen.getByText(text, { exact: true })).toBeVisible();
});
it("the stuck fixture identifies the family and requires a reason before release", async () => {
  const requests: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { requests.push({ path, body: JSON.parse(String(init.body)) }); return new Response(null, { status: 204 }); });
  show(resultsStuck); expect(screen.getAllByTestId("mf-ad-results-stuck-row")).toHaveLength(1); expect(screen.getByTestId("mf-ad-results-stuck-row")).toHaveTextContent("Family 7f3c");
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_release })); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); expect(requests).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Worker stopped; checked claim" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm }));
  await waitFor(() => expect(requests).toEqual([{ path: "/admin/api/results/stuck/family-7f3c/release", body: { reason: "Worker stopped; checked claim" } }]));
});
it("rebuilding one family posts its scope, account and reason", async () => {
  const requests: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { requests.push({ path, body: JSON.parse(String(init.body)) }); return new Response(JSON.stringify({ execution_id: 76, dispatched: true })); });
  show(resultsStuck); fireEvent.click(screen.getByTestId("mf-ad-results-rebuild"));
  fireEvent.change(screen.getByRole("combobox", { name: copy.NEW_scope }), { target: { value: "family" } });
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_account }), { target: { value: "family-22b9" } });
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Recheck stored results" } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm }));
  await waitFor(() => expect(requests).toEqual([{ path: "/admin/api/results/rebuild", body: { scope: "family", account_id: "family-22b9", reason: "Recheck stored results" } }]));
});
it("Support sees no rebuild or release button", () => { show(resultsStuck, resultsSupport); expect(screen.queryByTestId("mf-ad-results-rebuild")).not.toBeInTheDocument(); expect(screen.queryByRole("button", { name: copy.NEW_release })).not.toBeInTheDocument(); });
it("results API reads snapshots, returns the started execution and propagates conflicts", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(wireResults))); await expect(fetchResults()).resolves.toEqual(toResultsData(wireResults));
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ execution_id: 76, dispatched: true }), { status: 202 }));
  await expect(rebuildResults({ scope: "all", account_id: null, reason: "Checked" })).resolves.toEqual({ execution_id: 76, dispatched: true });
  vi.stubGlobal("fetch", async () => new Response(null, { status: 409 })); await expect(releaseStuck("family-7f3c", "Checked")).rejects.toThrow("Admin request failed (409)");
});
// fix/admin-rc6: GET /admin/api/results sends {runs, stuck[].started_at}; the progress card and the time column were blank.
it("real payload: the latest rebuild and the stuck family both show", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(wireResults)));
  render(<MemoryRouter><ResultsPage me={resultsOps} /></MemoryRouter>);
  expect(await screen.findByTestId("mf-ad-results-progress")).toHaveAttribute("aria-valuenow", "100");
  const row = screen.getByTestId("mf-ad-results-stuck-row");
  expect(row).toHaveTextContent(wireResults.stuck[0].account_label);
  expect(row).toHaveTextContent("4 Dec 15:30");
  expect(screen.getByRole("columnheader", { name: copy.NEW_stuckSince })).toBeVisible();
});
