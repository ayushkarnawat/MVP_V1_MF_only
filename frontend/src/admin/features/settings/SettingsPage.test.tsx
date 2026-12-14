import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { SettingsPage } from "./SettingsPage";
import { settingsMockup, settingsHistory, settingsOwner, settingsSupport } from "./fixtures";
import { settingsCopy as copy } from "./settingsCopy";
import { fetchSettings, fetchSettingHistory, scheduleSetting, toSettingRow, type WireSettingRow } from "./settingsApi";
import wireJson from "../../fixtures/wire/admin_settings.json";
const wire = wireJson as WireSettingRow[];
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(me = settingsOwner) { return render(<MemoryRouter><SettingsPage initialData={settingsMockup} me={me} now="2026-12-01" /></MemoryRouter>); }
it("state 8 shows six contract-key rows and the exact table copy", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible();
  for (const label of copy.segments) expect(screen.getByText(label, { exact: true })).toBeVisible();
  for (const head of copy.headers.filter(Boolean)) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  const rows = screen.getAllByTestId("mf-ad-settings-row"); expect(rows).toHaveLength(6);
  rows.forEach((row, i) => { for (const value of [settingsMockup[i].key, settingsMockup[i].used_by, settingsMockup[i].value_text, "1 Dec 2026", settingsMockup[i].next_change]) expect(row).toHaveTextContent(value); });
  expect(rows[3]).toHaveTextContent("overview.small_holding_pct"); expect(rows[3]).toHaveTextContent("2.0"); expect(rows[4]).toHaveTextContent("xray.change_pct"); expect(rows[4]).toHaveTextContent("0.20 from 1 Jan");
  expect(document.body.textContent).not.toMatch(/\bpp\b/);
});
it("History opens the drawer; scheduling requires value, a date today or later, and reason", async () => {
  const writes: { path: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { if (init.method === "POST") { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(JSON.stringify({ id: 42 })); } return new Response(JSON.stringify(settingsHistory)); });
  show(); fireEvent.click(within(screen.getAllByTestId("mf-ad-settings-row")[3]).getByRole("button", { name: copy.history }));
  const drawer = await screen.findByTestId("mf-ad-settings-drawer"); expect(drawer).toHaveTextContent("overview.small_holding_pct"); expect(within(drawer).getByText(copy.smallHoldingDescription)).toBeVisible();
  await waitFor(() => expect(drawer).toHaveTextContent("Stakeholder ask, 27 Nov review"));
  for (const text of [copy.history, copy.now, copy.seed, copy.created, copy.seedReason, copy.scheduleNew, copy.valueHint, copy.dateHint, copy.reasonHint, copy.required, copy.cancel]) expect(drawer).toHaveTextContent(text);
  const value = within(drawer).getByRole("spinbutton", { name: copy.newValue }); const date = within(drawer).getByLabelText(copy.effectiveFrom); const reason = within(drawer).getByRole("textbox", { name: copy.reason }); const submit = within(drawer).getByTestId("mf-ad-settings-schedule");
  fireEvent.change(value, { target: { value: "" } }); fireEvent.change(date, { target: { value: "" } }); fireEvent.change(reason, { target: { value: "" } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(value, { target: { value: "1.5" } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(date, { target: { value: "2027-01-01" } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(reason, { target: { value: copy.reasonExample } }); fireEvent.change(date, { target: { value: "2026-11-30" } }); fireEvent.click(submit); expect(writes).toHaveLength(0);
  fireEvent.change(date, { target: { value: "2027-01-01" } }); fireEvent.click(submit);
  await waitFor(() => expect(writes).toEqual([{ path: "/admin/api/settings", body: { key: "overview.small_holding_pct", value: "1.5", effective_from: "2027-01-01", reason: copy.reasonExample } }]));
});
it("Support has no setting write controls", () => { show(settingsSupport); expect(screen.queryByRole("button", { name: copy.schedule })).not.toBeInTheDocument(); expect(screen.queryByTestId("mf-ad-settings-schedule")).not.toBeInTheDocument(); });
it("settings API uses the existing settings writer and per-key history route", async () => {
  const calls: { path: string; init: RequestInit }[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { calls.push({ path, init }); return new Response(JSON.stringify(path.endsWith("/history") ? settingsHistory : init.method === "POST" ? { id: 42 } : wire)); });
  await expect(fetchSettings()).resolves.toEqual(wire.map(toSettingRow)); await expect(fetchSettingHistory("overview.small_holding_pct")).resolves.toEqual(settingsHistory); await scheduleSetting("overview.small_holding_pct", { value: "1.5", effective_from: "2027-01-01", reason: "Reviewed" });
  expect(calls.map(call => call.path)).toEqual(["/admin/api/settings", "/admin/api/settings/overview.small_holding_pct/history", "/admin/api/settings"]);
  expect(JSON.parse(String(calls[2].init.body))).toEqual({ key: "overview.small_holding_pct", value: "1.5", effective_from: "2027-01-01", reason: "Reviewed" });
});
// fix/admin-rc6: the real GET /admin/api/settings payload has from_/by/state, not since/used_by; the page threw on `since.split`.
it("real payload: every setting row renders with its value and date", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify(wire)));
  render(<MemoryRouter><SettingsPage me={settingsSupport} /></MemoryRouter>);
  await waitFor(() => expect(screen.getByText("admin.session_idle_minutes")).toBeVisible());
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  const override = wire.find((row) => row.from_ !== null)!;
  expect(screen.getByText(override.key)).toBeVisible();
  expect(screen.getAllByText("1 Jan 2007").length).toBeGreaterThan(0);
  expect(screen.queryByText("[object Object]")).not.toBeInTheDocument();
});
