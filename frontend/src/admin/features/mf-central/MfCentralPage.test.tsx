import { cleanup, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { MfCentralPage } from "./MfCentralPage";
import { mfcOn, mfcOff, mfcOwner } from "./fixtures";
import { mfCentralCopy as copy } from "./mfCentralCopy";
import { fetchMfCentral, toMfcData, type WireMfcPage } from "./mfCentralApi";
import wireJson from "../../fixtures/wire/admin_mf_central.json";
const wire = wireJson as WireMfcPage;
import { visibleNav } from "../../lib/adminNav";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("flag on: renders usage, by-day data, member rows and policy from the API", () => {
  render(<MemoryRouter><MfCentralPage initialData={mfcOn} me={mfcOwner} /></MemoryRouter>); expect(screen.getByRole("heading", { name: copy.NEW_title })).toBeVisible(); expect(screen.getByText(copy.NEW_subtitle)).toBeVisible(); expect(screen.getAllByTestId("mf-ad-mfc-tile")).toHaveLength(3);
  for (const text of [copy.NEW_used, copy.NEW_limit, copy.NEW_percent, copy.NEW_byDay, copy.NEW_byMember, copy.NEW_policy]) expect(screen.getByText(text, { exact: true })).toBeVisible(); expect(screen.getByText(/^3,?184$/)).toBeVisible(); expect(screen.getByText(/^12,?000$/)).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-mfc-member-row"); expect(rows).toHaveLength(3); mfcOn.by_member.forEach((member, i) => { expect(within(rows[i]).getByText(member.member_label, { exact: true })).toBeVisible(); expect(rows[i]).toHaveTextContent(String(member.used)); });
});
it("flag off: MF Central has no nav entry, content, request or usage tiles", () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); const me = { ...mfcOwner, features: { mfcentral: false } }; expect(visibleNav(me).some(entry => entry.id === "mf-central")).toBe(false); render(<MemoryRouter><MfCentralPage initialData={mfcOff} me={me} /></MemoryRouter>); expect(screen.queryByRole("heading", { name: copy.NEW_title })).not.toBeInTheDocument(); expect(screen.queryByTestId("mf-ad-mfc-tile")).not.toBeInTheDocument(); expect(screen.queryByTestId("mf-ad-mfc-member-row")).not.toBeInTheDocument(); expect(fetch).not.toHaveBeenCalled();
});
it("MF Central API reads the page and propagates flag-off 404", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(wire))).mockResolvedValueOnce(new Response(null, { status: 404 })); vi.stubGlobal("fetch", fetch); await expect(fetchMfCentral()).resolves.toEqual(toMfcData(wire)); expect(fetch.mock.calls[0][0]).toBe("/admin/api/mf-central"); await expect(fetchMfCentral()).rejects.toThrow("Admin request failed (404)");
});
// fix/admin-rc6: the real payload sends by_day/by_member as objects; the page threw "by_day.map is not a function".
it("real payload: renders days, members and policy values", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(wire)));
  render(<MemoryRouter><MfCentralPage me={mfcOwner} /></MemoryRouter>);
  const rows = await screen.findAllByTestId("mf-ad-mfc-member-row");
  expect(rows).toHaveLength(Object.keys(wire.by_member).length);
  for (const day of Object.keys(wire.by_day)) expect(screen.getByText(day)).toBeVisible();
  expect(screen.queryByText("undefined")).not.toBeInTheDocument();
  expect(screen.getByText("01-01")).toBeVisible();
  expect(screen.getByText("500")).toBeVisible();
});
