import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { QualityPage } from "./QualityPage";
import { qualityEmpty, qualityMockup, qualityOps, qualitySupport } from "./fixtures";
import { qualityCopy as copy } from "./qualityCopy";
import { fetchQueue, resolveDifference } from "./qualityApi";
import wireTiles from "../../fixtures/wire/admin_quality.json";
import wireQueue from "../../fixtures/wire/admin_quality_queue.json";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(data = qualityMockup, me = qualityOps) { return render(<MemoryRouter><QualityPage initialData={data} me={me} /></MemoryRouter>); }
it("state 4 shows four tiles, the negative Held tone and three rows with both source texts", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  const tiles = screen.getAllByTestId("mf-ad-quality-tile"); expect(tiles).toHaveLength(4);
  tiles.forEach((tile, i) => { for (const text of [copy.tileLabels[i], qualityMockup.tiles[i].value, copy.tileNotes[i]]) expect(within(tile).getByText(text, { exact: true })).toBeVisible(); });
  expect(tiles[1]).toHaveAttribute("data-tone", "neg");
  for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-quality-row"); expect(rows).toHaveLength(3);
  rows.forEach((row, i) => { const data = qualityMockup.rows[i]; for (const text of [data.account_label, data.folio_label, data.what, data.side_a.text, data.side_b.text, data.kind === "units_differ" ? undefined : data.action_label].filter((t): t is string => Boolean(t))) expect(row).toHaveTextContent(text); });
});
it("resolve requires a reason and posts the action and reason once", async () => {
  const requests: { path: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { requests.push({ path, body: JSON.parse(String(init.body)) }); return new Response(null, { status: 204 }); });
  show(); fireEvent.click(screen.getByTestId("mf-ad-quality-resolve"));
  const dialog = screen.getByRole("dialog"); const submit = within(dialog).getByRole("button", { name: copy.NEW_save });
  fireEvent.click(submit); expect(requests).toHaveLength(0);
  fireEvent.click(within(dialog).getByRole("radio", { name: copy.NEW_discard }));
  fireEvent.change(within(dialog).getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Synthetic duplicate checked" } });
  fireEvent.click(submit);
  await waitFor(() => expect(requests).toEqual([{ path: "/admin/api/quality/held-alpha/resolve", body: { action: "discard", reason: "Synthetic duplicate checked" } }]));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
});
it("empty quality data shows the new empty state", () => { show(qualityEmpty); expect(screen.queryAllByTestId("mf-ad-quality-row")).toHaveLength(0); expect(screen.getByText(copy.NEW_empty)).toBeVisible(); });
it("Support has no resolution button", () => { show(qualityMockup, qualitySupport); expect(screen.queryByTestId("mf-ad-quality-resolve")).not.toBeInTheDocument(); expect(screen.queryByRole("button", { name: copy.seen })).not.toBeInTheDocument(); });
it("queue filters are encoded and the resolution adapter preserves its body", async () => {
  const requests: { path: string; init: RequestInit }[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { requests.push({ path, init }); return init.method === "POST" ? new Response(null, { status: 204 }) : new Response(JSON.stringify(qualityMockup.rows)); });
  await expect(fetchQueue("held", "next + page")).resolves.toEqual(qualityMockup.rows);
  expect(requests[0].path).toBe("/admin/api/quality/queue?kind=held&cursor=next+%2B+page");
  await resolveDifference("held-alpha", { action: "discard", reason: "Checked" });
  expect(JSON.parse(String(requests[1].init.body))).toEqual({ action: "discard", reason: "Checked" });
});
// fix/admin-rc6: GET /admin/api/quality sends four counts (no `tiles`), so the four tiles were blank.
it("real payload: the four tiles show the backend counts", async () => {
  vi.stubGlobal("fetch", async (path: string) => new Response(JSON.stringify(path.includes("/queue") ? wireQueue : wireTiles)));
  render(<MemoryRouter><QualityPage me={qualityOps} /></MemoryRouter>);
  await waitFor(() => expect(screen.getAllByTestId("mf-ad-quality-tile")).toHaveLength(4));
  const tiles = screen.getAllByTestId("mf-ad-quality-tile");
  expect(tiles[0]).toHaveTextContent(copy.tileLabels[0]);
  expect(tiles[0]).toHaveTextContent(String(wireTiles.source_differences));
  expect(screen.getByText(copy.NEW_empty)).toBeVisible();
});
it("units-differ rows have no button; a near link offers Seen only", () => {
  show();
  const rows = screen.getAllByTestId("mf-ad-quality-row");
  expect(within(rows[1]).queryByRole("button")).not.toBeInTheDocument();
  fireEvent.click(within(rows[2]).getByRole("button"));
  expect(within(screen.getByRole("dialog")).getAllByRole("radio").map((node) => node.getAttribute("value"))).toEqual(["seen"]);
});
