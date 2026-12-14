import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router";
import { JobsPage } from "./JobsPage";
import { jobsCopy as copy } from "./jobsCopy";
import { jobsMockup, jobsDrift, jobsNotChecked, jobsOwner, jobsSupport, JOBS_NOW, runsMockup } from "./fixtures";
import { fetchJobs, fetchRuns } from "./jobsApi";
import type { JobsResponse } from "../../lib/adminTypes";
import wireJobsJson from "../../fixtures/wire/admin_jobs.json";
const wireJobs = wireJobsJson as unknown as JobsResponse;

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(data = jobsMockup, me = jobsOwner) {
  return render(<MemoryRouter><JobsPage initialData={data} me={me} nowIso={JOBS_NOW} /></MemoryRouter>);
}
function row(name: string) {
  const found = screen.getAllByTestId("mf-ad-jobs-row").find(node => node.getAttribute("data-job") === name);
  if (!found) throw new Error(`Missing job ${name}`);
  return found;
}
it("shows every state 3 string and every job cell verbatim", () => {
  show();
  expect(screen.getByRole("heading", { name: copy.title })).toBeVisible();
  expect(screen.getByText(copy.subtitle, { exact: true })).toBeVisible();
  expect(screen.getByRole("button", { name: copy.refresh })).toBeVisible();
  const table = screen.getByTestId("mf-ad-jobs-table");
  for (const head of copy.headers) expect(within(table).getAllByRole("columnheader", { name: head }).length).toBeGreaterThan(0);
  const expected = [
    ["nav-daily", "06:00, 10:30, 14:00", "Today 10:30", "4 min", "OK", "—", "14:00", "Run now"],
    ["benchmark-daily", "06:00", "Yesterday 06:00", "—", "Missed", "—", "Tomorrow 06:00", "Run now"],
    ["stock-fundamentals", "05:55", "Today 05:55", "2 min", "Failed", "—", "Tomorrow", "Log", "Run now"],
    ["portfolio-disclosures", "05:45, days 1–20", "Today 05:45", "11 min", "Attention", "3 · HDFC late, JM 406, ITI unreadable", "Tomorrow", "See warnings"],
    ["analytics-recompute-all", "06:30", "Today 06:30", "18 min", "OK", "—", "Tomorrow", "Summary"],
    ["backup", "01:00", "Today 01:00", "6 min", "OK", "—", "Tomorrow", "Log"],
    ["fund-managers-monthly", "10th, 06:00", "10 Nov", "9 min", "Attention", "2", "10 Dec", "See warnings"],
  ];
  expect(screen.getAllByTestId("mf-ad-jobs-row").map(node => node.getAttribute("data-job"))).toEqual(expected.map(cells => cells[0]));
  expected.forEach(cells => {
    for (const text of cells) expect(within(row(cells[0])).getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
    expect(within(row(cells[0])).getByTestId("mf-ad-jobs-status")).toHaveTextContent(cells[4]);
  });
  expect(screen.getByTestId("mf-ad-jobs-drift")).toHaveTextContent(copy.matchedBanner("09:00"));
});
it("shows the four summary cards in order and the failed and missed tones", () => {
  show();
  const cards = screen.getAllByTestId("mf-ad-jobs-summary-card");
  expect(cards).toHaveLength(4);
  [["Runs today", "41", "since 00:00 IST"], ["Failed", "1", "stock-fundamentals, 05:55"], ["Warnings", "3", "in runs that finished"], ["Missed", "1", "benchmark-daily didn't start"]].forEach((texts, index) => {
    texts.forEach(text => expect(within(cards[index]).getByText(text, { exact: true })).toBeVisible());
  });
  expect(cards[1]).toHaveAttribute("data-tone", "neg");
  expect(cards[3]).toHaveAttribute("data-tone", "neg");
});
it("a run-now link is absent for jobs with can_run_now false and roles without jobs.run", () => {
  const view = show();
  expect(within(row("nav-daily")).getByTestId("mf-ad-jobs-run-now")).toBeVisible();
  expect(within(row("backup")).queryByTestId("mf-ad-jobs-run-now")).not.toBeInTheDocument();
  view.unmount(); show(jobsMockup, jobsSupport);
  expect(screen.queryAllByTestId("mf-ad-jobs-run-now")).toHaveLength(0);
});
it("Run now opens a dialog with the selected job", () => {
  show(); fireEvent.click(within(row("nav-daily")).getByTestId("mf-ad-jobs-run-now"));
  expect(screen.getByTestId("mf-ad-runnow-dialog")).toHaveAttribute("role", "dialog");
  expect(screen.getByRole("dialog")).toHaveTextContent("nav-daily");
  expect(screen.getByTestId("mf-ad-runnow-reason")).toBeRequired();
});
it.each([
  ["stock-fundamentals", "mf-ad-jobs-log"],
  ["portfolio-disclosures", "mf-ad-jobs-warnings-link"],
])("%s opens a side panel with the redacted excerpt", async (job, id) => {
  vi.stubGlobal("fetch", async (path: string) => {
    if (!path.startsWith(`/admin/api/jobs/${job}/runs`)) throw new Error("Unexpected endpoint");
    return new Response(JSON.stringify({ ...runsMockup, rows: runsMockup.rows.map(run => ({ ...run, job })) }));
  });
  show(); fireEvent.click(within(row(job)).getByTestId(id));
  const panel = await screen.findByTestId("mf-ad-runpanel");
  expect(await within(panel).findByText(runsMockup.rows[0].log_excerpt!, { exact: true })).toBeVisible();
  expect(panel).not.toHaveTextContent(/ABCDE1234F|Bearer\s+\S+/);
});
it("drift shows the names that differ, read-only, with no fix button", () => {
  show(jobsDrift);
  const banner = screen.getByTestId("mf-ad-jobs-drift");
  expect(banner).toHaveTextContent(copy.NEW_drift);
  for (const name of ["watch-missed-runs", "obsolete-job", "nav-daily"]) expect(banner).toHaveTextContent(name);
  expect(within(banner).queryAllByRole("button")).toHaveLength(0);
  expect(within(banner).queryAllByRole("link")).toHaveLength(0);
});
it("not-checked shows the new sentence", () => {
  show(jobsNotChecked);
  expect(screen.getByTestId("mf-ad-jobs-drift")).toHaveTextContent(copy.NEW_notChecked);
  expect(screen.queryByText(copy.matchedBanner("09:00"), { exact: true })).not.toBeInTheDocument();
});
it("Refresh reloads and keeps the row focus", async () => {
  vi.stubGlobal("fetch", async (path: string) => {
    if (path !== "/admin/api/jobs") throw new Error("Unexpected endpoint");
    return new Response(JSON.stringify(jobsDrift));
  });
  show();
  const target = within(row("stock-fundamentals")).getByTestId("mf-ad-jobs-log");
  target.focus(); fireEvent.click(screen.getByRole("button", { name: copy.refresh }));
  await waitFor(() => expect(screen.getByTestId("mf-ad-jobs-drift")).toHaveTextContent(copy.NEW_drift));
  expect(within(row("stock-fundamentals")).getByTestId("mf-ad-jobs-log")).toHaveFocus();
});
it("jobs API loads the catalogue and encodes run history cursors", async () => {
  const urls: string[] = [];
  vi.stubGlobal("fetch", async (path: string) => {
    urls.push(path);
    return new Response(JSON.stringify(path === "/admin/api/jobs" ? jobsMockup : runsMockup));
  });
  await expect(fetchJobs()).resolves.toEqual(jobsMockup);
  await expect(fetchRuns("nav-daily", 42)).resolves.toEqual(runsMockup);
  expect(urls[0]).toBe("/admin/api/jobs");
  const history = new URL(urls[1], "https://example.test");
  expect(history.pathname).toBe("/admin/api/jobs/nav-daily/runs");
  expect(history.searchParams.get("before")).toBe("42");
});
// fix/admin-rc6: the real GET /admin/api/jobs payload; the actions column must stay reachable with many warnings.
it("real payload: every job row keeps its Log / Run now column pinned and the warnings clamped", async () => {
  const manyWarnings = Array.from({ length: 20 }, (_, i) => `Invented warning number ${i + 1} with a long explanation`);
  const payload = { ...wireJobs, rows: wireJobs.rows.map((r, i) => (i === 0 ? { ...r, warnings: manyWarnings, status: "attention" } : r)) };
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(payload)));
  render(<MemoryRouter><JobsPage me={jobsOwner} /></MemoryRouter>);
  await waitFor(() => expect(screen.getAllByTestId("mf-ad-jobs-row")).toHaveLength(wireJobs.rows.length));
  for (const cell of screen.getAllByTestId("mf-ad-jobs-actions")) {
    expect(cell).toHaveClass("mf-ad-jobs-actions");
    expect(cell.textContent).toMatch(/Log|See warnings|Run now|Summary/);
  }
  const first = screen.getAllByTestId("mf-ad-jobs-row")[0];
  const warn = first.querySelector(".mf-ad-jobs-warn")!;
  expect(warn.getAttribute("title")).toContain("Invented warning number 20");
  expect(warn.querySelector(".mf-ad-jobs-warn-text")).not.toBeNull();
});
