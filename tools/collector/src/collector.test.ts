import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import type { PanelActions, PanelState } from "@panel/usePanelState";
import type { PanelApi } from "@panel/panelApi";
import { intakeCollecting } from "../../../frontend/src/admin/features/pipelines/panel/fixtures";
import { belongsToHouse, determineFilename, targetPath, subfolder, confirmHost, isQuarantined, type Quarantined } from "./downloads";
import { connect } from "./connect";
import due from "../../../frontend/src/admin/features/pipelines/panel/fixtures/due_list_admin.json";

const panelHook = vi.hoisted(() => ({ use: vi.fn() }));
vi.mock("@panel/usePanelState", () => ({ usePanelState: panelHook.use }));
vi.mock("react-dom/client", () => ({ createRoot: () => ({ render: vi.fn() }) }));
afterEach(() => vi.unstubAllGlobals());

const active = { period: "2026-12-31", kind: "holdings", amc_name: "Kotak Mutual Fund", short_name: "Kotak", allowed_hosts: ["kotak.com"] };
const item = { url: "https://kotak.com/x.xlsx", finalUrl: "", referrer: "https://kotak.com/page?q=secret#x", filename: "x.xlsx" };
function storage(initial: Record<string, unknown> = {}) {
  const data = { ...initial };
  return { data, get: vi.fn(async () => data), set: vi.fn(async (value: Record<string, unknown>) => { Object.assign(data, value); }), remove: vi.fn(async (key: string) => { delete data[key]; }) };
}
describe("collector", () => {
  it("requests exactly the three permissions and only the Admin host", () => {
    const manifest = JSON.parse(readFileSync(new URL("../manifest.json", import.meta.url), "utf8"));
    expect(manifest.permissions).toEqual(["sidePanel", "downloads", "storage"]);
    expect(manifest.host_permissions).toEqual(["__COLLECTOR_BASE__/*"]);
    expect(manifest.externally_connectable.matches).toEqual(["__COLLECTOR_BASE__/*"]);
    expect(manifest.key).toBe("__COLLECTOR_KEY__");
  });
  it("requires https and an exact host or true subdomain across the three addresses", () => {
    for (const url of ["https://hsbc.co.in/x", "https://www.hsbc.co.in/x"]) expect(belongsToHouse({ url, finalUrl: "", referrer: "" }, ["hsbc.co.in"])).toBe(true);
    for (const url of ["https://evilhsbc.co.in", "https://hsbc.co.in.evil.com", "http://hsbc.co.in"]) expect(belongsToHouse({ url, finalUrl: "", referrer: "" }, ["hsbc.co.in"])).toBe(false);
    expect(belongsToHouse({ url: "", finalUrl: "", referrer: "https://hsbc.co.in" }, ["hsbc.co.in"])).toBe(true);
  });
  it("reads the site out of a file the page built itself", async () => {
    const session = storage({ active }); const suggest = vi.fn();
    await determineFilename({ ...item, url: "blob:https://www.kotak.com/1b2c", referrer: "" }, suggest, { session, local: storage() });
    expect(suggest).toHaveBeenCalledExactlyOnceWith({ filename: targetPath(active.period, "Kotak", "x.xlsx"), conflictAction: "uniquify" });
    expect(belongsToHouse({ url: "blob:https://other.com/1", finalUrl: "", referrer: "" }, active.allowed_hosts)).toBe(false);
  });
  it("sanitizes Windows paths, preserves endings and shares the panel subfolder", () => {
    expect(targetPath("2026-12-31", "../CON", "../NUL.xlsx")).toBe("Unifolio/2026-12/_CON/_NUL.xlsx");
    expect(targetPath("2026-12", "Kotak", "<>:\"|?*\u0001... ")).toBe("Unifolio/2026-12/Kotak/file");
    expect(targetPath("2026-12", "Kotak", "x".repeat(200) + ".xlsx").split("/").at(-1)).toHaveLength(120);
    for (const row of due.items) expect(targetPath(due.period, row.short_name, "x.pdf")).toBe(`Unifolio/${subfolder(due.period, row.short_name)}/x.pdf`);
  });
  it("leaves unrelated downloads and inactive downloads entirely alone; suggests once even on errors", async () => {
    for (const session of [storage(), storage({ active }), { ...storage(), get: vi.fn().mockRejectedValue(new Error()) }]) {
      const local = storage(); const suggest = vi.fn();
      await determineFilename({ ...item, url: "https://other.com/x", referrer: "" }, suggest, { session, local });
      expect(suggest).toHaveBeenCalledExactlyOnceWith();
      expect(session.set).not.toHaveBeenCalled(); expect(local.set).not.toHaveBeenCalled();
    }
  });
  it("suggests once on an inactive house-site download and on a failed placement write", async () => {
    for (const session of [storage(), { ...storage({ active }), set: vi.fn().mockRejectedValue(new Error()) }]) {
      const suggest = vi.fn();
      await determineFilename(item, suggest, { session, local: storage() });
      expect(suggest).toHaveBeenCalledExactlyOnceWith();
    }
  });
  it("places accepted files and keeps only 200 sanitized page addresses", async () => {
    const session = storage({ active, placed: Array.from({ length: 200 }, () => ({ path: "old" })) });
    const suggest = vi.fn();
    await determineFilename(item, suggest, { session, local: storage() });
    expect(suggest).toHaveBeenCalledExactlyOnceWith({ filename: targetPath(active.period, "Kotak", "x.xlsx"), conflictAction: "uniquify" });
    expect(session.data.placed).toHaveLength(200);
    expect((session.data.placed as { pageUrl: string }[]).at(-1)?.pageUrl).toBe("https://kotak.com/page");
  });
  it("quarantines a new host on the house page, asks once, and remembers Yes or No", async () => {
    const session = storage({ active }); const local = storage();
    const download = { ...item, url: "https://cdn.example/x.xlsx" };
    for (let n = 0; n < 2; n++) await determineFilename(download, vi.fn(), { session, local });
    expect(session.data.confirmations).toHaveLength(1);
    expect((session.data.placed as { path: string }[])[0].path).toContain("/to-confirm/");
    await confirmHost(active.amc_name, "cdn.example", true, { session, local });
    const suggest = vi.fn(); await determineFilename(download, suggest, { session, local });
    expect(suggest.mock.calls[0][0].filename).not.toContain("to-confirm");
    await confirmHost(active.amc_name, "cdn.other", false, { session, local });
    expect(JSON.stringify(local.data)).not.toContain("cdn.other");
  });
  it("accepts connection only from the exact Admin origin and base without echoing the key", async () => {
    const local = storage(); const base = "https://admin.unifolio.in";
    for (const [origin, sentBase] of [[base + ".evil.com", base], [base, "https://other.com"]]) expect(await connect({ base: sentBase, id: "device-test", key: "secret", name: "Test" }, { origin }, base, local)).toEqual({ ok: false });
    expect(local.set).not.toHaveBeenCalled();
    expect(await connect({ base, id: "device-test", key: "secret", name: "Test" }, { origin: base }, base, local)).toEqual({ ok: true });
    expect(local.data.connection).toEqual({ base, id: "device-test", key: "secret", name: "Test" });
  });
  it("answers status only for the built origin and base, with the stored id and never the key", async () => {
    const base = "https://admin.unifolio.in";
    const local = storage({ connection: { base, id: "device-test", key: "secret", name: "Test" } });
    for (const origin of [base + ".evil.com", "http://admin.unifolio.in", undefined]) {
      expect(await connect({ ask: "status", base }, { origin }, base, local)).toEqual({ ok: false });
    }
    expect(await connect({ ask: "status", base: base + "/wrong" }, { origin: base }, base, local)).toEqual({ ok: false });
    expect(await connect({ ask: "status", base }, { origin: base }, base, local)).toEqual({ ok: true, id: "device-test" });
    for (const initial of [{}, { connection: { base, key: "secret" } }, { connection: { base: "https://other.test", id: "other", key: "secret" } }]) {
      expect(await connect({ ask: "status", base }, { origin: base }, base, storage(initial))).toEqual({ ok: true, id: null });
    }
    expect(local.set).not.toHaveBeenCalled();
  });
});

it("shows stopped, waiting, checking file counts and the busy line by the HousePanel rules", async () => {
  vi.stubGlobal("document", { getElementById: () => null });
  const { Panel } = await import("./sidepanel");
  const actions: PanelActions = {
    addNote: vi.fn(), openHouse: vi.fn(), notOutYet: vi.fn(), start: vi.fn(), stop: vi.fn(), checkNow: vi.fn(), saveNow: vi.fn(), cancel: vi.fn(),
    markClosed: vi.fn(), retry: vi.fn(), sendWaiting: vi.fn(), clearFolder: vi.fn(), chooseFolder: vi.fn(), back: vi.fn(), dropFiles: vi.fn(),
  };
  const api: PanelApi = { due: vi.fn(), start: vi.fn(), get: vi.fn(), upload: vi.fn(), removeFile: vi.fn(), check: vi.fn(), save: vi.fn(), cancel: vi.fn() };
  const state: PanelState = { due: null, intake: intakeCollecting, screen: "list", uploads: [], notes: [], savedThisSession: [], offline: false, keyInvalid: false, closed: [], collecting: false, folderState: null, folderFiles: 0, busyElsewhere: true };
  for (const mode of ["stopped", "waiting", "checking"] as const) {
    panelHook.use.mockReturnValue([{ ...state, intake: { ...intakeCollecting, error: mode === "stopped" ? "check_stopped" : null, status: "checking", waiting: mode === "waiting" } }, actions]);
    const html = renderToStaticMarkup(createElement(Panel, { api }));
    expect(html).toContain("Another tab is collecting already.");
    if (mode === "stopped") { expect(html).toContain("The check stopped."); expect(html).toContain("Check again"); }
    if (mode === "waiting") { expect(html).toContain("Waiting for another check to finish."); expect(html).not.toContain("Checking "); }
    else expect(html).toContain(`Checking ${intakeCollecting.files.length} ${intakeCollecting.files.length === 1 ? "file" : "files"}…`);
  }
});

it("remembers a file from an unconfirmed address, also as Chrome's second copy, for its own house only", async () => {
  const session = storage({ active }); const local = storage();
  await determineFilename({ url: "https://cdn.example/x.xlsx", finalUrl: "https://cdn.example/x.xlsx", referrer: "https://kotak.com/page", filename: "x.xlsx" }, vi.fn(), { session, local });
  const rows = local.data.quarantined as Quarantined[];
  expect(isQuarantined("x (1).xlsx", active.amc_name, rows, [])).toBe(true);
  expect(isQuarantined("x.xlsx", active.amc_name, rows, ["cdn.example"])).toBe(false);
  expect(isQuarantined("x.xlsx", "Other Mutual Fund", rows, [])).toBe(false);
  expect(isQuarantined("y.xlsx", active.amc_name, rows, [])).toBe(false);
});

it("a good file of the same name from the house's own site ends the block", async () => {
  const session = storage({ active });
  const local = storage({ quarantined: [{ name: "x.xlsx", house: active.amc_name, host: "cdn.example" }, { name: "x.xlsx", house: "Other", host: "cdn.example" }] });
  await determineFilename({ url: "https://kotak.com/x.xlsx", finalUrl: "https://kotak.com/x.xlsx", referrer: "https://kotak.com/page", filename: "x.xlsx" }, vi.fn(), { session, local });
  expect(local.data.quarantined).toEqual([{ name: "x.xlsx", house: "Other", host: "cdn.example" }]);
});

it("names the site when a page hides where the download came from", async () => {
  const session = storage({ active });
  await determineFilename({ ...item, referrer: "" }, vi.fn(), { session, local: storage() });
  expect((session.data.placed as { pageUrl: string | null }[]).at(-1)?.pageUrl).toBe("https://kotak.com/");
});
