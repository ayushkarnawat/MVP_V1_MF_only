import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { SourcesPage } from "./SourcesPage";
import { sourcesOneMoved, sourcesOps, sourcesSupport } from "./fixtures";
import { sourcesCopy as copy } from "./sourcesCopy";
import { acknowledgeSource, checkSourcesNow, fetchSources, type WireSourceRow } from "./sourcesApi";
import wireAllJson from "../../fixtures/wire/admin_sources_all.json";
const wireAll = wireAllJson as WireSourceRow[];
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(me = sourcesOps) { return render(<MemoryRouter><SourcesPage initialData={sourcesOneMoved} me={me} /></MemoryRouter>); }
it("state 7 shows every source row and both explanatory panels verbatim", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  for (const text of [...copy.segments([4, 4, 4, 4]), copy.userFacingTitle, copy.userFacingBody, copy.emailsTitle, copy.emailsBody]) expect(screen.getByText(text, { exact: true })).toBeVisible();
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
it("source adapters ask for every source once and post the reason", async () => {
  const paths: string[] = []; vi.stubGlobal("fetch", async (path: string) => { paths.push(path); return path.endsWith("/acknowledge") ? new Response(null, { status: 204 }) : new Response(JSON.stringify(path.includes("/jobs/") ? { execution_id: 74 } : wireAll)); });
  await expect(fetchSources()).resolves.toHaveLength(wireAll.length);
  await acknowledgeSource("kfintech-soa", "Checked"); await expect(checkSourcesNow("Checked")).resolves.toEqual({ execution_id: 74 });
  expect(paths).toEqual(["/admin/api/sources?view=all", "/admin/api/sources/kfintech-soa/acknowledge", "/admin/api/jobs/check-sources-daily/run"]);
});
// fix/admin-rc6: the real GET /admin/api/sources payload (backend wire sample), not a drawn shape.
it("real payload: the Changed tab fills Source, Expected, Seen today, First seen and Emailed", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(wireAll)));
  render(<MemoryRouter><SourcesPage me={sourcesOps} /></MemoryRouter>);
  const changed = wireAll.filter((row) => row.state === "changed");
  await waitFor(() => expect(screen.getAllByTestId("mf-ad-sources-row")).toHaveLength(changed.length));
  const row = screen.getAllByTestId("mf-ad-sources-row")[0];
  const cells = within(row).getAllByRole("cell");
  expect(cells[0]).toHaveTextContent("kfintech_soa_request_page");
  expect(cells[1]).toHaveTextContent("mfs.kfintech.com");
  expect(cells[2]).toHaveTextContent("404");
  expect(cells[3]).toHaveTextContent("SOA request");
  expect(cells[4]).toHaveTextContent("3 Dec 17:30");
  expect(cells[5]).toHaveTextContent("3 Dec 17:30");
  expect(within(row).getByTestId("mf-ad-sources-ack")).toBeVisible();
  expect(screen.getByText(`Changed · ${changed.length}`)).toBeVisible();
  expect(screen.getByText(`All · ${wireAll.length}`)).toBeVisible();
  fireEvent.click(screen.getByText(`User-facing · ${wireAll.filter((r) => r.users_sent_here).length}`));
  expect(screen.getAllByTestId("mf-ad-sources-row")).toHaveLength(wireAll.filter((r) => r.users_sent_here).length);
});
