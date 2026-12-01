import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { ReferencePage } from "./ReferencePage";
import { escalationQueue, referenceOps, referenceReviewer } from "./fixtures";
import { referenceCopy as copy } from "./referenceCopy";
import { fetchReference, keepOldReference, verifyReference } from "./referenceApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(me = referenceOps) { return render(<MemoryRouter><ReferencePage initialData={escalationQueue} me={me} /></MemoryRouter>); }
it("state 10 shows five reference rows and the selected comparison panel", () => {
  show(); for (const text of [copy.title, copy.subtitle, copy.refetch, copy.addRow, copy.panelNote, copy.oldLabel, copy.fetchedLabel, copy.sourceNote, copy.publishNote]) expect(screen.getByText(text, { exact: true })).toBeVisible(); expect(screen.getByTestId("mf-ad-reference-seg")).toBeInTheDocument();
  for (const text of copy.segments) expect(screen.getByText(text, { exact: true })).toBeVisible(); for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible(); expect(screen.getAllByTestId("mf-ad-reference-row")).toHaveLength(5);
  for (const row of escalationQueue.rows) for (const text of [row.kind, row.name, row.fetched_value, row.source_label, row.status]) expect(screen.getAllByText(text, { exact: true }).length).toBeGreaterThan(0);
  expect(screen.getByText("mfa••••@example.test")).toBeVisible(); expect(screen.getByText("mfa••••s@example.test")).toBeVisible(); expect(screen.getByRole("link", { name: copy.openSource })).toHaveAttribute("href", "https://example.test/amfi"); expect(screen.getByTestId("mf-ad-reference-verify")).toHaveTextContent(copy.verify); expect(screen.getByTestId("mf-ad-reference-keep-old")).toHaveTextContent(copy.keepOld);
});
it.each([["mf-ad-reference-verify", "/verify"], ["mf-ad-reference-keep-old", "/keep-old"]])("%s requires a reason and posts the selected row", async (id, suffix) => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(null, { status: 204 }); }); show(); fireEvent.click(screen.getByTestId(id)); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Official list checked" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); await waitFor(() => expect(writes).toEqual([{ path: `/admin/api/reference/escalation/kotak${suffix}`, body: { reason: "Official list checked" } }]));
});
it("Reviewer sees only tax-class overrides and no escalation contacts or write actions", () => {
  show(referenceReviewer); expect(screen.getByText(copy.segments[2], { exact: true })).toBeVisible(); for (const label of [copy.segments[0], copy.segments[1], copy.segments[3], copy.segments[4]]) expect(screen.queryByText(label, { exact: true })).not.toBeInTheDocument(); expect(screen.queryByText("mfa••••@example.test")).not.toBeInTheDocument(); expect(screen.queryByTestId("mf-ad-reference-verify")).not.toBeInTheDocument(); expect(screen.queryByTestId("mf-ad-reference-keep-old")).not.toBeInTheDocument();
});
it("reference APIs preserve tab, id and reason", async () => {
  const calls: { path: string; body: unknown }[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { calls.push({ path, body: init.body ? JSON.parse(String(init.body)) : null }); return init.method === "POST" ? new Response(null, { status: 204 }) : new Response(JSON.stringify(escalationQueue)); });
  await expect(fetchReference("escalation")).resolves.toEqual(escalationQueue); await verifyReference("kotak", "Checked"); await keepOldReference("kotak", "Checked"); expect(calls).toEqual([{ path: "/admin/api/reference/escalation", body: null }, { path: "/admin/api/reference/escalation/kotak/verify", body: { reason: "Checked" } }, { path: "/admin/api/reference/escalation/kotak/keep-old", body: { reason: "Checked" } }]);
});
