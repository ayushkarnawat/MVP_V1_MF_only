import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { PrivacyPage } from "./PrivacyPage";
import { privacyMockup, privacyOwner } from "./fixtures";
import { privacyCopy as copy } from "./privacyCopy";
import { eraseRequest, logPrivacyRequest, closeRequest, exportRequest, toPrivacyRow, type WirePrivacyRequest } from "./privacyApi";
import wirePrivacyJson from "../../fixtures/wire/admin_privacy.json";
const wirePrivacy = wirePrivacyJson as WirePrivacyRequest[];
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show() { return render(<MemoryRouter><PrivacyPage initialData={privacyMockup} me={privacyOwner} /></MemoryRouter>); }
it("state 16 shows all four requests, exact headings, due labels and footer", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible(); expect(screen.getByText(copy.footer)).toBeVisible();
  for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-privacy-row"); expect(rows).toHaveLength(4);
  rows.forEach((row, i) => { const data = privacyMockup[i]; for (const text of [data.received_label, data.account_label, data.kind_label, data.due_label, data.status_label, data.action_label]) expect(row).toHaveTextContent(text); });
  expect(screen.getByTestId("mf-ad-privacy-log")).toHaveTextContent(copy.log);
});
it("erasure requires the exact typed family label as well as a reason", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(null, { status: 204 }); });
  show(); fireEvent.click(within(screen.getAllByTestId("mf-ad-privacy-row")[1]).getByTestId("mf-ad-privacy-erase"));
  const label = screen.getByRole("textbox", { name: copy.NEW_confirmLabel }); const reason = screen.getByRole("textbox", { name: copy.NEW_reason }); const submit = screen.getByRole("button", { name: copy.NEW_erase });
  fireEvent.change(label, { target: { value: "Family 0000" } }); fireEvent.change(reason, { target: { value: "Request checked" } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(label, { target: { value: "Family 4c10" } }); fireEvent.change(reason, { target: { value: " " } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(reason, { target: { value: "Request checked" } }); fireEvent.click(submit);
  await waitFor(() => expect(writes).toEqual([{ path: `/admin/api/privacy/${privacyMockup[1].id}/erase`, body: { confirm: "Family 4c10", reason: "Request checked" } }]));
});
it("logging a request cannot submit without the audit reason", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (_path: string, init: RequestInit) => { writes.push(JSON.parse(String(init.body))); return new Response(JSON.stringify(privacyMockup[0])); });
  show(); fireEvent.click(screen.getByTestId("mf-ad-privacy-log"));
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_account }), { target: { value: privacyMockup[0].account_id } });
  fireEvent.change(screen.getByRole("combobox", { name: copy.NEW_kind }), { target: { value: "access" } });
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_detail }), { target: { value: "Synthetic access request" } });
  fireEvent.change(screen.getByLabelText(copy.NEW_received), { target: { value: "2026-11-30T09:12" } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_save })); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Request received" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_save }));
  await waitFor(() => expect(writes).toHaveLength(1)); expect(writes[0]).toEqual(expect.objectContaining({ reason: "Request received", kind: "access" }));
});
it("privacy actions reject blank reasons including the audited ZIP export", async () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch);
  await expect(eraseRequest("r1", { confirm: "Family 4c10", reason: " " })).rejects.toThrow("Reason required");
  await expect(closeRequest("r1", " ")).rejects.toThrow("Reason required"); await expect(exportRequest("r1", " ")).rejects.toThrow("Reason required");
  await expect(logPrivacyRequest({ account_id: "a1", kind: "access", detail: "Synthetic", received_at: "2026-11-30T09:12:00+05:30", reason: " " })).rejects.toThrow("Reason required"); expect(fetch).not.toHaveBeenCalled();
});

it("the export action asks for a reason and the adapter sends it as an audit header", async () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch);
  // Downloads are available only after a separate admin has approved the request.
  const approved = { ...privacyMockup[0], download_approved: true, download_status: null, approved_by: "admin-beta" };
  render(<MemoryRouter><PrivacyPage initialData={[approved]} me={privacyOwner} /></MemoryRouter>);
  fireEvent.click(screen.getByTestId("mf-ad-privacy-export"));
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_export })); expect(fetch).not.toHaveBeenCalled(); expect(screen.getByRole("textbox", { name: copy.NEW_reason })).toBeRequired();
  fetch.mockResolvedValue(new Response(new Uint8Array([80, 75, 3, 4]), { headers: { "Content-Type": "application/zip" } }));
  const zip = await exportRequest(privacyMockup[0].id, "Access request checked"); expect(zip.size).toBe(4);
  expect(fetch.mock.calls[0][0]).toBe(`/admin/api/privacy/${privacyMockup[0].id}/export.zip`);
  expect(new Headers(fetch.mock.calls[0][1].headers).get("X-Admin-Reason")).toBe("Access request checked");
});
// fix/admin-rc6: the real GET /admin/api/privacy rows carry no *_label fields; Received, Kind, Due and Status were blank.
it("real payload: each column is filled from the backend request view", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(wirePrivacy)));
  render(<MemoryRouter><PrivacyPage me={privacyOwner} /></MemoryRouter>);
  const row = await screen.findByText("Invented household");
  const tr = row.closest("tr")!;
  const cells = within(tr).getAllByRole("cell");
  expect(cells[0]).toHaveTextContent("1 Dec");
  expect(cells[2]).toHaveTextContent("Access: Invented request for a copy of the data");
  expect(cells[3].textContent).toMatch(/^(in \d+ days?|today|overdue by \d+ days?)$/);
  expect(cells[4]).toHaveTextContent(wirePrivacy[0].download_status!);
});
it("toPrivacyRow labels due dates and closed requests", () => {
  const base = wirePrivacy[0];
  expect(toPrivacyRow(base, "2026-12-29T12:00:00Z").due_label).toBe("in 2 days");
  expect(toPrivacyRow(base, "2027-01-02T12:00:00Z").due_label).toBe("overdue by 2 days");
  expect(toPrivacyRow({ ...base, status: "done" }, "2026-12-29T12:00:00Z")).toMatchObject({ due_label: "—", status_label: "Done", action_label: "Record" });
});
