import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { FlagsPage } from "./FlagsPage";
import { flagsMockup, flagsOwner, flagsOps } from "./fixtures";
import { flagsCopy as copy } from "./flagsCopy";
import { fetchFlags, proposeFlag } from "./flagsApi";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
function show(me = flagsOwner, initialData = flagsMockup) { return render(<MemoryRouter><FlagsPage initialData={initialData} me={me} /></MemoryRouter>); }
it("state 11 uses switch roles and only the current environment is editable", () => {
  show(); expect(screen.getByRole("heading", { name: copy.title })).toBeVisible(); expect(screen.getByText(copy.subtitle)).toBeVisible(); expect(screen.getByText(copy.productionNote)).toBeVisible(); for (const head of copy.headers) expect(screen.getByRole("columnheader", { name: head })).toBeVisible();
  for (const flag of flagsMockup) for (const text of [flag.label, flag.note, flag.last_change]) expect(screen.getByText(text, { exact: true })).toBeVisible(); const switches = screen.getAllByTestId("mf-ad-flags-switch"); expect(switches).toHaveLength(12);
  flagsMockup.forEach((flag, i) => ["local", "staging", "production"].forEach((environment, j) => { const cell = flag.cells[environment as keyof typeof flag.cells]; const control = switches[i * 3 + j]; expect(control).toHaveAttribute("role", "switch"); expect(control).toHaveAttribute("aria-checked", String(cell.on)); expect(control).toHaveAttribute("aria-disabled", String(!cell.editable)); })); expect(document.body.textContent).not.toMatch(/Vault: connect (Gmail|Outlook)/);
});
it("staging toggle requires a reason and proposes the new value", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: JSON.parse(String(init.body)) }); return new Response(JSON.stringify({ id: 81 })); }); show(flagsOps); fireEvent.click(screen.getAllByTestId("mf-ad-flags-switch")[1]); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); expect(writes).toHaveLength(0);
  fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Synthetic UAT complete" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); await waitFor(() => expect(writes).toEqual([{ path: "/admin/api/flags", body: { key: "mfcentral", environment: "staging", on: false, allow_list: [], reason: "Synthetic UAT complete" } }]));
});
it("production requires a second Owner’s code and a reason before any proposal", () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); const production = flagsMockup.map(flag => ({ ...flag, cells: { local: { ...flag.cells.local, editable: false }, staging: { ...flag.cells.staging, editable: false }, production: { on: false, editable: true } } })); show({ ...flagsOwner, environment: "production" }, production); fireEvent.click(screen.getAllByTestId("mf-ad-flags-switch")[2]); expect(screen.getByLabelText(copy.NEW_secondOwnerCode)).toBeVisible(); fireEvent.change(screen.getByRole("textbox", { name: copy.NEW_reason }), { target: { value: "Release approved" } }); fireEvent.click(screen.getByRole("button", { name: copy.NEW_confirm })); expect(fetch).not.toHaveBeenCalled();
});
it("noncurrent environment controls cannot send writes", () => { const fetch = vi.fn(); vi.stubGlobal("fetch", fetch); show(); const controls = screen.getAllByTestId("mf-ad-flags-switch"); fireEvent.click(controls[0]); fireEvent.click(controls[2]); expect(screen.queryByRole("dialog")).not.toBeInTheDocument(); expect(fetch).not.toHaveBeenCalled(); });
it("flags API uses the audited proposal route", async () => {
  const writes: unknown[] = []; vi.stubGlobal("fetch", async (path: string, init: RequestInit) => { writes.push({ path, body: init.body ? JSON.parse(String(init.body)) : null }); return new Response(JSON.stringify(init.method === "POST" ? { id: 81 } : flagsMockup)); }); await expect(fetchFlags()).resolves.toEqual(flagsMockup); await proposeFlag({ key: "mfcentral", environment: "staging", on: false, allow_list: [], reason: "Checked" }); expect(writes).toEqual([{ path: "/admin/api/flags", body: null }, { path: "/admin/api/flags", body: { key: "mfcentral", environment: "staging", on: false, allow_list: [], reason: "Checked" } }]);
});
