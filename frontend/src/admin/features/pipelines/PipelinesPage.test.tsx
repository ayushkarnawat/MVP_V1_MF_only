import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { createMemoryRouter, RouterProvider } from "react-router";
import { StrictMode } from "react";
import { PipelinesPage } from "./PipelinesPage";
import { dueListAdmin, intakeCollecting, intakeReady, history, collectors } from "./panel/fixtures";
import { meOwner } from "../today/fixtures";
import type { CollectorDevice, Intake } from "./panel/types";

let rows: Intake[], devices: CollectorDevice[], removalFails: boolean;
let admin = meOwner;
let dueFails: boolean, historyFails: boolean, devicesFail: boolean;
let pageUrl: string;
let requests: { url: string; init?: RequestInit }[];
const house = dueListAdmin.items[0];
const device = { ...collectors[0], id: "device-test", revoked_at: null, expires_at: "2027-01-22T00:00:00Z" };
const secret = "one-use-test-key";
let intake: Intake;
beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] }); vi.setSystemTime(new Date("2026-12-22T12:00:00Z"));
  localStorage.clear(); sessionStorage.clear(); rows = [{ ...history[0], status: "saved", period: "2026-11-30" }]; devices = [];
  removalFails = false; dueFails = false; historyFails = false; devicesFail = false; requests = []; admin = meOwner; pageUrl = house.page_url;
  intake = { ...intakeCollecting, amc_name: house.amc_name, kind: house.kind, period: "2026-11-30", id: 901 };
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input); requests.push({ url, init });
    if (url === "/admin/api/me") return Response.json(admin);
    if (url.includes("/due")) return dueFails ? Response.json({}, { status: 500 }) : Response.json({ ...dueListAdmin, period: new URL(url, "https://example.test").searchParams.get("period") ?? "2026-11-30", items: [{ ...house, page_url: pageUrl, intake_id: 901 }, ...dueListAdmin.items.slice(1)] });
    if (url.includes("/remove")) {
      if (removalFails) return Response.json({}, { status: 500 });
      rows = rows.map(row => ({ ...row, status: "removed" })); return Response.json(rows[0]);
    }
    if (url.includes("/intakes?")) return historyFails ? Response.json({}, { status: 500 }) : Response.json(rows);
    if (url.endsWith("/collectors/device-test") && init?.method === "DELETE") {
      devices = devices.map(row => ({ ...row, revoked_at: "2026-12-22T12:00:00Z" })); return new Response(null, { status: 204 });
    }
    if (url.endsWith("/collectors")) {
      if (init?.method === "POST") { devices = [device]; return Response.json({ device, key: secret }); }
      return devicesFail ? Response.json({}, { status: 500 }) : Response.json(devices);
    }
    if (url.endsWith("/cancel")) return new Response(null, { status: 204 });
    if (url.endsWith("/save")) { intake = { ...intake, status: "saved" }; return Response.json(intake); }
    if (/\/intakes\/\d+$/.test(url)) return Response.json(intake);
    throw new Error(`Unexpected request: ${url}`);
  }));
});
afterEach(() => { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
function show(search = "", strict = false) {
  const router = createMemoryRouter([{ path: "/admin/pipelines", element: <PipelinesPage me={admin} /> }], { initialEntries: ["/admin/pipelines" + search] });
  render(strict ? <StrictMode><RouterProvider router={router} /></StrictMode> : <RouterProvider router={router} />); return router;
}
function extension(confirmed = true, id: string | null = null) {
  vi.stubGlobal("chrome", { runtime: { sendMessage: (_id: string, message: { ask?: string }, callback: (value: unknown) => void) => callback(message.ask === "status" ? { ok: true, id } : { ok: confirmed }) } });
}
it("uses the server default without adding month; month change sends one due request and closes the house", async () => {
  const router = show(); fireEvent.click(await screen.findByRole("button", { name: house.short_name }));
  expect(await screen.findByTestId("amc-house-panel")).toBeVisible();
  expect(router.state.location.search).toContain("house="); expect(router.state.location.search).not.toContain("month=");
  requests = []; fireEvent.change(screen.getByTestId("amc-month"), { target: { value: "2026-10-31" } });
  await waitFor(() => expect(requests.filter(row => row.url.includes("/due"))).toHaveLength(1));
  expect(requests.find(row => row.url.includes("/due"))?.url).toBe("/admin/api/pipelines/due?period=2026-10-31");
  expect(screen.queryByTestId("amc-house-panel")).not.toBeInTheDocument(); expect(router.state.location.search).toBe("?month=2026-10-31");
});
it("coalesces due requests on month mount under the Admin entry point's StrictMode", async () => {
  show("", true); await screen.findAllByTestId("amc-table-row"); requests = [];
  fireEvent.change(screen.getByTestId("amc-month"), { target: { value: "2026-10-31" } });
  await waitFor(() => expect(screen.getByTestId("amc-month")).toHaveValue("2026-10-31"));
  expect(requests.filter(row => row.url.includes("/due"))).toHaveLength(1);
});
it("restores a deep link, clears on Escape and same row, and restores with back", async () => {
  const router = show(`?month=2026-11-30&house=${encodeURIComponent(house.amc_name)}&kind=${house.kind}`);
  fireEvent.keyDown(await screen.findByTestId("amc-house-panel"), { key: "Escape" });
  await waitFor(() => expect(router.state.location.search).toBe("?month=2026-11-30"));
  await act(() => router.navigate(-1)); expect(await screen.findByTestId("amc-house-panel")).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: house.short_name }));
  await waitFor(() => expect(screen.queryByTestId("amc-house-panel")).not.toBeInTheDocument());
});
it("opens a factsheet address with the matching kind and never guesses the kind", async () => {
  const router = show("?house=Kotak+Mahindra+Mutual+Fund&kind=factsheet&month=2026-11-30");
  expect(await screen.findByTestId("amc-house-panel")).toBeVisible();
  const selected = screen.getAllByTestId("amc-table-row").find(row => row.getAttribute("aria-selected") === "true");
  expect(selected).toHaveTextContent("Kotak"); expect(selected).toHaveTextContent("Factsheet");
  await act(() => router.navigate("?house=Kotak+Mahindra+Mutual+Fund&kind=holdings&month=2026-11-30"));
  expect(screen.queryByTestId("amc-house-panel")).not.toBeInTheDocument();
});
it.each(["?house=unknown&kind=holdings", `?house=${encodeURIComponent(house.amc_name)}&kind=invalid`, "?month=2026-11-31&tab=unknown", "?month=2026-12-31"])("ignores impossible address values: %s", async search => {
  show(search); await screen.findAllByTestId("amc-table-row");
  expect(screen.queryByTestId("amc-house-panel")).not.toBeInTheDocument();
  expect(requests.some(row => /\/intakes\/901|period=2026-11-31|period=2026-12-31/.test(row.url))).toBe(false);
});
it("polling never reopens a house or starts an intake", async () => {
  intake = { ...intake, status: "checking" }; show(`?house=${encodeURIComponent(house.amc_name)}&kind=${house.kind}`);
  await screen.findByTestId("amc-house-panel");
  await waitFor(() => expect(requests.filter(row => row.url.endsWith("/intakes/901"))).toHaveLength(1));
  await act(async () => { await new Promise(resolve => setTimeout(resolve, 2200)); });
  expect(requests.filter(row => row.url.endsWith("/intakes/901"))).toHaveLength(2);
  expect(requests.some(row => row.init?.method === "POST")).toBe(false);
});
it.each([false, true])("removal reloads history and due, or keeps the dialog on failure (fails=%s)", async fails => {
  removalFails = fails; show("?tab=history"); fireEvent.click(await screen.findByTestId("amc-remove"));
  fireEvent.change(within(screen.getByRole("dialog")).getByRole("textbox"), { target: { value: "Wrong month" } });
  requests = []; fireEvent.click(screen.getByTestId("amc-remove-confirm"));
  if (fails) {
    expect(await screen.findByRole("alert")).toBeVisible(); expect(screen.getByRole("dialog")).toBeVisible();
    removalFails = false;
    fireEvent.change(within(screen.getByRole("dialog")).getByRole("textbox"), { target: { value: "Wrong month" } });
    fireEvent.click(screen.getByTestId("amc-remove-confirm"));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  }
  else {
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    await waitFor(() => expect(requests.some(row => row.url.includes("/intakes?period=2026-11-30"))).toBe(true));
    expect(requests.some(row => row.url.includes("/due"))).toBe(true);
  }
});
it("history Open uses the row month and house in the month tab", async () => {
  rows = [{ ...intake, status: "open", period: "2026-10-31" }]; const router = show("?tab=history");
  fireEvent.click(within(await screen.findByTestId("amc-history-row")).getByRole("button"));
  expect(await screen.findByTestId("amc-house-panel")).toBeVisible();
  expect(new URLSearchParams(router.state.location.search).get("month")).toBe("2026-10-31");
  expect(new URLSearchParams(router.state.location.search).get("tab")).toBeNull();
});
it.each([true, false])("connect confirms or revokes without exposing the key (confirmed=%s)", async confirmed => {
  extension(confirmed); const spies = [vi.spyOn(console, "log"), vi.spyOn(console, "error"), vi.spyOn(console, "warn")];
  const router = show("?tab=collector"); const button = await screen.findByTestId("amc-connect");
  fireEvent.click(button); fireEvent.click(button);
  await waitFor(() => expect(requests.filter(row => row.init?.method === "POST")).toHaveLength(1));
  if (confirmed) await waitFor(() => expect(screen.queryByTestId("amc-connect")).not.toBeInTheDocument());
  else await waitFor(() => expect(requests.filter(row => row.init?.method === "DELETE")).toHaveLength(1));
  expect(requests.filter(row => row.init?.method === "DELETE")).toHaveLength(confirmed ? 0 : 1);
  expect(document.body.textContent + router.state.location.search + JSON.stringify(localStorage) + JSON.stringify(sessionStorage)).not.toContain(secret);
  for (const spy of spies) expect(JSON.stringify(spy.mock.calls)).not.toContain(secret);
});
it("does not create a device without an extension", async () => {
  show("?tab=collector"); await screen.findByTestId("amc-connect-state");
  expect(screen.queryByTestId("amc-connect")).not.toBeInTheDocument(); expect(requests.some(row => row.init?.method === "POST")).toBe(false);
});
it("denies access without pipelines.run and sends no pipeline requests", async () => {
  admin = { ...meOwner, permissions: [] }; show();
  expect(await screen.findByRole("alert")).toHaveTextContent("You are not allowed to open this page.");
  expect(requests.some(row => row.url.includes("/pipelines"))).toBe(false);
});
it.each(["history", "collector"])("restores tab=%s on reload and back", async tab => {
  const router = show(`?tab=${tab}`);
  expect(await screen.findByTestId(tab === "history" ? "amc-history-row" : "amc-connect-state")).toBeVisible();
  fireEvent.click(screen.getByRole("tab", { name: "This month" }));
  await screen.findAllByTestId("amc-table-row"); expect(router.state.location.search).toBe("");
  await act(() => router.navigate(-1));
  expect(await screen.findByTestId(tab === "history" ? "amc-history-row" : "amc-connect-state")).toBeVisible();
});
it("offers exactly the last 12 finished month ends at an India month boundary", async () => {
  vi.setSystemTime(new Date("2026-12-31T18:30:00Z")); show();
  const month = await screen.findByTestId("amc-month");
  expect(within(month).getAllByRole("option").map(option => (option as HTMLOptionElement).value)).toEqual([
    "2026-12-31", "2026-11-30", "2026-10-31", "2026-09-30", "2026-08-31", "2026-07-31", "2026-06-30", "2026-05-31", "2026-04-30", "2026-03-31", "2026-02-28", "2026-01-31",
  ]);
});
it.each(["https://fund.example.test/files", "http://fund.example.test/files", "javascript:void(0)"])("opens only https synchronously from the click: %s", async url => {
  pageUrl = url; const open = vi.spyOn(window, "open").mockReturnValue(null);
  show(`?house=${encodeURIComponent(house.amc_name)}&kind=${house.kind}`);
  fireEvent.click(await screen.findByTestId("amc-open-page"));
  if (url.startsWith("https:")) expect(open).toHaveBeenCalledExactlyOnceWith(url, "_blank", "noopener");
  else expect(open).not.toHaveBeenCalled();
});
it("cancel from the hook clears the house address", async () => {
  intake = { ...intakeReady, amc_name: house.amc_name, kind: house.kind, id: 901, period: "2026-11-30" };
  const router = show(`?house=${encodeURIComponent(house.amc_name)}&kind=${house.kind}`);
  fireEvent.click(await screen.findByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(new URLSearchParams(router.state.location.search).has("house")).toBe(false));
  expect(screen.queryByTestId("amc-house-panel")).not.toBeInTheDocument();
});
it("reloads history after a save even when the month tab is open", async () => {
  intake = { ...intakeReady, amc_name: house.amc_name, kind: house.kind, id: 901, period: "2026-11-30" };
  show(`?house=${encodeURIComponent(house.amc_name)}&kind=${house.kind}`);
  fireEvent.click(await screen.findByTestId("amc-save"));
  await waitFor(() => expect(requests.some(row => row.url.includes("/intakes?period=2026-11-30"))).toBe(true));
});
it.each(["due", "history", "devices"])("shows the existing Admin error for a failed %s load", async resource => {
  dueFails = resource === "due"; historyFails = resource === "history"; devicesFail = resource === "devices";
  show(resource === "history" ? "?tab=history" : resource === "devices" ? "?tab=collector" : "");
  expect(await screen.findByRole("alert")).toHaveTextContent("Something went wrong on this page.");
});
it.each(["unknown", "revoked", "expired", "connected"])("derives browser state from the stored id and server device: %s", async state => {
  extension(true, "device-test"); devices = state === "unknown" ? [] : [{ ...device, revoked_at: state === "revoked" ? "2026-12-01T00:00:00Z" : null, expires_at: state === "expired" ? "2026-12-01T00:00:00Z" : device.expires_at }];
  show("?tab=collector");
  const text = await screen.findByTestId("amc-connect-state");
  expect(text).toHaveTextContent(state === "connected" ? "This browser is connected until 22 Jan 2027." : state === "expired" ? "This browser is no longer connected." : "The Collector is installed. It is not connected yet.");
});
