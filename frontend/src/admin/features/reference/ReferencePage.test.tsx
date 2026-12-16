import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { ReferencePage } from "./ReferencePage";
import { escalationQueue, referenceOps, referenceReviewer } from "./fixtures";
import { referenceCopy as copy } from "./referenceCopy";
import { fetchReference, keepOldReference, toReferenceEntry, verifyReference } from "./referenceApi";
import wireEscalationJson from "../../fixtures/wire/admin_reference_escalation.json";
const wireEscalation = wireEscalationJson as Record<string, unknown>[] & { id: string; name: string }[];
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(me = referenceOps) { return render(<MemoryRouter><ReferencePage initialData={escalationQueue} me={me} /></MemoryRouter>); }
it("state 10 shows five reference rows and the selected comparison panel", () => {
  show(); for (const text of [copy.title, copy.subtitle, copy.refetch, copy.addRow, copy.panelNote, copy.oldLabel, copy.fetchedLabel, copy.sourceNote, copy.publishNote]) expect(screen.getByText(text, { exact: true })).toBeVisible(); expect(screen.getByTestId("mf-ad-reference-seg")).toBeInTheDocument();
  expect(screen.getByText("Escalation · 3 to verify", { exact: true })).toBeVisible();
  for (const text of copy.segments.slice(1)) expect(screen.getByText(text, { exact: true })).toBeVisible(); for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible(); expect(screen.getAllByTestId("mf-ad-reference-row")).toHaveLength(5);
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
  const calls: { path: string; body: unknown }[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { calls.push({ path, body: init.body ? JSON.parse(String(init.body)) : null }); return init.method === "POST" ? new Response(null, { status: 204 }) : new Response(JSON.stringify(wireEscalation)); });
  await expect(fetchReference("escalation")).resolves.toMatchObject({ tab: "escalation", rows: [{ id: wireEscalation[0].id, name: wireEscalation[0].name }] }); await verifyReference("kotak", "Checked"); await keepOldReference("kotak", "Checked"); expect(calls).toEqual([{ path: "/admin/api/reference/escalation", body: null }, { path: "/admin/api/reference/escalation/kotak/verify", body: { reason: "Checked" } }, { path: "/admin/api/reference/escalation/kotak/keep-old", body: { reason: "Checked" } }]);
});
// fix/admin-rc6: the real GET /admin/api/reference/escalation payload is a bare list; the page failed on `res.rows[0]`.
it("real payload: the escalation tab lists the row and opens the comparison panel", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(wireEscalation)));
  render(<MemoryRouter initialEntries={["/admin/reference/escalation"]}><ReferencePage me={referenceOps} /></MemoryRouter>);
  await waitFor(() => expect(screen.getAllByText("Invented Wire Mutual Fund").length).toBeGreaterThan(0));
  expect(screen.queryByText(copy.NEW_error)).not.toBeInTheDocument();
  expect(screen.getAllByText("new-desk@example.invalid").length).toBeGreaterThan(0);
  expect(screen.getByText("old-desk@example.invalid")).toBeVisible();
});
it("each backend tab shape maps to a table row", () => {
  expect(toReferenceEntry("exit_loads", { id: 7, scheme_id: "s", name: "Fund A", value: { pct: "1", days: 365 }, effective_from: "2026-01-01", approved_by: "x" }))
    .toMatchObject({ id: "7", fetched_value: "1% within 365 days", status: "Verified" });
  expect(toReferenceEntry("tax_class_overrides", { scheme_id: "s1", name: "Fund B", tax_class: "equity", tax_class_override: null }))
    .toMatchObject({ id: "s1", fetched_value: "equity", status: "Default" });
  expect(toReferenceEntry("sebi_registers", { reg_no: "INA000", kind: "RIA", name: "Adviser", valid_from: "2020-01-01", valid_to: null, synced_at: null }))
    .toMatchObject({ name: "Adviser", fetched_value: "INA000", status: "Valid" });
  expect(toReferenceEntry("arn_cache", { arn_code: "ARN-1", distributor_name: "Dist", status: "active" }))
    .toMatchObject({ id: "ARN-1", name: "Dist", status: "active" });
});

it("escalation_label_count_equals_listed_rows", () => {
  const threeRows = {
    ...escalationQueue,
    rows: escalationQueue.rows.slice(0, 3),
  };
  render(<MemoryRouter><ReferencePage initialData={threeRows} me={referenceOps} /></MemoryRouter>);
  expect(screen.getByText("Escalation · 3 to verify", { exact: true })).toBeVisible();
  expect(screen.getAllByTestId("mf-ad-reference-row")).toHaveLength(3);
});

it("escalation_label_has_no_number_when_zero", () => {
  const zeroUnverified = {
    ...escalationQueue,
    rows: escalationQueue.rows.filter((row) => row.status.toLowerCase().startsWith("verified")),
  };
  render(<MemoryRouter><ReferencePage initialData={zeroUnverified} me={referenceOps} /></MemoryRouter>);
  expect(screen.getByText("Escalation", { exact: true })).toBeVisible();
  expect(screen.queryByText(/to verify/)).not.toBeInTheDocument();
});
