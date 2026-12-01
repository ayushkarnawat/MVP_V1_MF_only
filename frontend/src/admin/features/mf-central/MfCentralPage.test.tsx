import { cleanup, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { MfCentralPage } from "./MfCentralPage";
import { mfcOn, mfcOff, mfcOwner } from "./fixtures";
import { mfCentralCopy as copy } from "./mfCentralCopy";
import { fetchMfCentral } from "./mfCentralApi";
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
  const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(mfcOn))).mockResolvedValueOnce(new Response(null, { status: 404 })); vi.stubGlobal("fetch", fetch); await expect(fetchMfCentral()).resolves.toEqual(mfcOn); expect(fetch.mock.calls[0][0]).toBe("/admin/api/mf-central"); await expect(fetchMfCentral()).rejects.toThrow("Admin request failed (404)");
});
