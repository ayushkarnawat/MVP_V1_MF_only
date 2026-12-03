import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { SourcesPage } from "./SourcesPage";
import { sourcesOneMoved, sourcesOps, sourcesSupport } from "./fixtures";
import { sourcesCopy as copy } from "./sourcesCopy";
import { acknowledgeSource, checkSourcesNow, fetchSources } from "./sourcesApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(me = sourcesOps) { return render(<MemoryRouter><SourcesPage initialData={sourcesOneMoved} me={me} /></MemoryRouter>); }
it("state 7 shows every source row and both explanatory panels verbatim", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  for (const text of [...copy.segments, copy.userFacingTitle, copy.userFacingBody, copy.emailsTitle, copy.emailsBody]) expect(screen.getByText(text, { exact: true })).toBeVisible();
  for (const head of copy.headers.filter(Boolean)) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-sources-row"); expect(rows).toHaveLength(4);
  rows.forEach((row, i) => { const data = sourcesOneMoved.rows[i]; for (const text of [data.label, data.note, data.expected, data.seen_today, data.used_by, data.first_seen, data.emailed].filter(Boolean)) expect(row).toHaveTextContent(text); });
  expect(screen.getByTestId("mf-ad-sources-ack")).toHaveTextContent(copy.acknowledge);
  expect(screen.getByTestId("mf-ad-sources-check-now")).toHaveTextContent(copy.checkNow);
  // C11: these controls are reference copy only until their code exists.
  for (const name of [copy.addSource, copy.updateAddress]) expect(screen.getByRole("button", { name })).toHaveAttribute("aria-disabled", "true");
});
it("Mark as known requires a reason and posts the source name", async () => {
  const requests: unknown[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { requests.push({ path, body: JSON.parse(String(init.body)) }); return new Response(null, { status: 204 }); });
  show(); fireEvent.click(screen.getByTestId("mf-ad-sources-ack"));
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); expect(requests).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Source issue checked" } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm }));
  await waitFor(() => expect(requests).toEqual([{ path: "/admin/api/sources/kfintech-soa/acknowledge", body: { reason: "Source issue checked" } }]));
});
it("Check now queues check-sources-daily through the worker API", async () => {
  const requests: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { requests.push({ path, body: JSON.parse(String(init.body)) }); return new Response(JSON.stringify({ execution_id: 74 })); });
  show(); fireEvent.click(screen.getByTestId("mf-ad-sources-check-now"));
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Recheck moved source" } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm }));
  await waitFor(() => expect(requests).toEqual([{ path: "/admin/api/jobs/check-sources-daily/run", body: { params: {}, dry_run: false, reason: "Recheck moved source" } }]));
});
it("Support has no source write button", () => {
  show(sourcesSupport); for (const id of ["mf-ad-sources-ack", "mf-ad-sources-check-now"]) expect(screen.queryByTestId(id)).not.toBeInTheDocument();
  for (const name of [copy.addSource, copy.updateAddress]) expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
});
it("source adapters preserve the selected view, reason and queued response", async () => {
  const paths: string[] = []; vi.stubGlobal("fetch", async (path: string) => { paths.push(path); return path.endsWith("/acknowledge") ? new Response(null, { status: 204 }) : new Response(JSON.stringify(path.includes("/jobs/") ? { execution_id: 74 } : sourcesOneMoved.rows)); });
  await expect(fetchSources("user-facing")).resolves.toEqual(sourcesOneMoved.rows);
  await acknowledgeSource("kfintech-soa", "Checked"); await expect(checkSourcesNow("Checked")).resolves.toEqual({ execution_id: 74 });
  expect(paths).toEqual(["/admin/api/sources?view=user-facing", "/admin/api/sources/kfintech-soa/acknowledge", "/admin/api/jobs/check-sources-daily/run"]);
});
