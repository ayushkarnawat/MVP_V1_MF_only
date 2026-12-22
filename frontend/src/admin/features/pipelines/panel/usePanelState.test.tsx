import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { dueList, intakeCollecting, intakeReady, intakeProblems } from "./fixtures";
import { PanelApiError, type PanelApi } from "./panelApi";
import { wasSent, rememberSent, type FolderAccess } from "./folderPickup";
import type { Intake } from "./types";
import { forgetAllUnsent, usePanelState } from "./usePanelState";

const open: Intake = { ...intakeCollecting, files: [], expected_labels: ["One"], missing_labels: ["One"] };
const item = { ...dueList.items[1], intake_id: null };
const options = { source: "admin_collect" as const, subfolder: () => "" };
function apiFake(change: Partial<PanelApi> = {}): PanelApi {
  return {
    due: async () => dueList, start: async () => open, get: async () => open,
    upload: async () => ({ duplicate: false, file: intakeCollecting.files[0], intake: open }),
    removeFile: async () => open, check: async () => intakeReady, save: async () => ({ ...intakeReady, status: "saved" }),
    cancel: async () => undefined, ...change,
  };
}
const flush = async () => { await act(async () => { for (let n = 0; n < 20; n++) await Promise.resolve(); }); };
beforeEach(() => { localStorage.clear(); forgetAllUnsent(); vi.useFakeTimers(); vi.setSystemTime(new Date("2026-12-22T10:00:00Z")); });
afterEach(() => { cleanup(); vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

describe("panel state", () => {
  it("exposes local notes and forwards per-file provenance", async () => {
    const upload = vi.fn().mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
    const api = apiFake({ upload });
    const pageUrlFor = vi.fn(async () => "https://house.example/source?private=1");
    const { result } = renderHook(() => usePanelState(api, null, { ...options, source: "extension", pageUrlFor }));
    await flush();
    await act(async () => result.current[1].openHouse(item));
    act(() => result.current[1].addNote({ kind: "not_from_site", name: "x.xlsx" }));
    expect(result.current[0].notes).toContainEqual({ kind: "not_from_site", name: "x.xlsx" });
    await act(async () => result.current[1].dropFiles([new File(["x"], "x.xlsx")]));
    await flush();
    expect(pageUrlFor).toHaveBeenCalledTimes(1);
    expect(upload.mock.calls[0][2]).toBe("https://house.example/source");
  });
  it("opens without creating, drops with admin_drop, and keeps files on network failure", async () => {
    const start = vi.fn().mockResolvedValue(open);
    const api = apiFake({ start, upload: async () => { throw new PanelApiError(0, null); } });
    const { result } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse(item));
    expect(start).not.toHaveBeenCalled();
    expect(result.current[0].screen).toBe("collect");
    await act(async () => result.current[1].dropFiles([new File(["x"], "keep.xlsx")]));
    await flush();
    expect(start).toHaveBeenCalledExactlyOnceWith(item.kind, item.amc_name, dueList.period, "admin_drop");
    expect(result.current[0].offline).toBe(true);
    expect(result.current[0].notes).toContainEqual({ kind: "send_failed", name: "keep.xlsx" });
  });

  it("checks once when closed labels cover the missing list", async () => {
    const check = vi.fn().mockResolvedValue(intakeReady);
    const api = apiFake({ check });
    const { result } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
    act(() => result.current[1].markClosed("One"));
    await flush();
    expect(result.current[0].closed).toEqual(["One"]);
    expect(result.current[0].screen).toBe("check");
    expect(check).toHaveBeenCalledTimes(1);
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 43 }));
    expect(check).toHaveBeenCalledTimes(1);
  });

  it("checks a complete expected list but never guesses without last month's list", async () => {
    const check = vi.fn().mockResolvedValue(intakeReady);
    const api = apiFake({ check, get: async () => ({ ...open, missing_labels: [] }) });
    const { result } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
    await flush();
    expect(check).toHaveBeenCalledTimes(1);
    api.get = async () => ({ ...open, expected_labels: [], missing_labels: [] });
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 43 }));
    await flush();
    expect(check).toHaveBeenCalledTimes(1);
    expect(result.current[0].screen).toBe("collect");
  });

  it("polls every two seconds, ignores late house answers, and stops on back", async () => {
    let release: ((value: Intake) => void) | undefined;
    const get = vi.fn().mockResolvedValueOnce({ ...open, status: "checking" })
      .mockImplementationOnce(() => new Promise<Intake>(resolve => { release = resolve; }))
      .mockResolvedValue(open);
    const api = apiFake({ get });
    const { result } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
    await act(async () => vi.advanceTimersByTimeAsync(2000));
    await act(async () => result.current[1].openHouse({ ...item, amc_name: "Other Fund", intake_id: null }));
    await act(async () => release?.(intakeReady));
    expect(result.current[0].intake).toBeNull();
    act(() => result.current[1].back());
    await act(async () => vi.advanceTimersByTimeAsync(6000));
    expect(get).toHaveBeenCalledTimes(2);
  });

  it("marks an invalid key and routes bad files to problems", async () => {
    const api = apiFake({ get: async () => { throw new PanelApiError(401, "key_invalid"); } });
    const { result } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
    expect(result.current[0].keyInvalid).toBe(true);
    api.get = async () => intakeProblems;
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 43 }));
    expect(result.current[0].screen).toBe("problems");
  });

  it("keeps checking after a temporary polling failure and aborts a poll on unmount", async () => {
    let signal: AbortSignal | undefined;
    const get = vi.fn<PanelApi["get"]>()
      .mockResolvedValueOnce({ ...open, status: "checking" })
      .mockRejectedValueOnce(new PanelApiError(503, null))
      .mockImplementationOnce((_id, value) => { signal = value; return new Promise(() => undefined); });
    const api = apiFake({ get });
    const { result, unmount } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
    await act(async () => vi.advanceTimersByTimeAsync(2000));
    expect(result.current[0].offline).toBe(true);
    await act(async () => vi.advanceTimersByTimeAsync(2000));
    expect(get).toHaveBeenCalledTimes(3);
    unmount();
    expect(signal?.aborted).toBe(true);
    await act(async () => vi.advanceTimersByTimeAsync(6000));
    expect(get).toHaveBeenCalledTimes(3);
  });

  it("keeps check_stopped on the current screen and adds each saved intake once", async () => {
    let stored = open;
    const api = apiFake({ get: async () => stored, check: async () => ({ ...open, error: "check_stopped" }),
      save: async () => { stored = { ...intakeReady, status: "saved" }; return stored; } });
    const { result } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
    await act(async () => result.current[1].checkNow());
    expect(result.current[0].screen).toBe("collect");
    await act(async () => result.current[1].saveNow());
    await act(async () => result.current[1].saveNow());
    expect(result.current[0].screen).toBe("saved");
    expect(result.current[0].savedThisSession).toHaveLength(1);
  });

  it("ignores late uploads after another house opens", async () => {
    let release: ((value: Awaited<ReturnType<PanelApi["upload"]>>) => void) | undefined;
    let signal: AbortSignal | undefined;
    const api = apiFake({ upload: (_id, _file, _url, _progress, value) => {
      signal = value;
      return new Promise(resolve => { release = resolve; });
    } });
    const { result } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse(item));
    await act(async () => result.current[1].dropFiles([new File(["x"], "late.xlsx")]));
    await act(async () => result.current[1].openHouse({ ...item, amc_name: "Other Fund" }));
    expect(signal?.aborted).toBe(true);
    await act(async () => release?.({ duplicate: false, file: intakeCollecting.files[0], intake: intakeReady }));
    expect(result.current[0].intake).toBeNull();
    expect(result.current[0].uploads).toEqual([]);
    expect(result.current[0].screen).toBe("collect");
  });

  it("defers a house for two days and preserves server counts and order after expiry", async () => {
    const api = apiFake();
    const { result, unmount } = renderHook(() => usePanelState(api, null, options));
    await flush();
    act(() => result.current[1].notOutYet(dueList.items[0]));
    expect(result.current[0].due?.items.at(-1)).toEqual(dueList.items[0]);
    expect(result.current[0].due?.to_do).toBe(dueList.to_do);
    unmount();
    const next = renderHook(() => usePanelState(api, null, options));
    await flush();
    expect(next.result.current[0].due?.items.at(-1)).toEqual(dueList.items[0]);
    await act(async () => vi.advanceTimersByTimeAsync(2 * 86400_000));
    expect(next.result.current[0].due?.items).toEqual(dueList.items);
  });

  it("takes only stable, recent downloads while collecting and stops on stop", async () => {
    let input = new File(["x"], "stable.xlsx", { lastModified: Date.now() });
    const partialRead = vi.fn();
    const handle = { kind: "file", name: "stable.xlsx", getFile: async () => input } as FileSystemFileHandle;
    const partial = { kind: "file", name: "partial.xlsx.crdownload", getFile: partialRead } as unknown as FileSystemFileHandle;
    const began = Date.now();
    const old = { kind: "file", name: "old.xlsx", getFile: async () => new File(["x"], "old.xlsx", { lastModified: began - 1000 }) } as FileSystemFileHandle;
    const sent = { kind: "file", name: "sent.xlsx", getFile: async () => new File(["x"], "sent.xlsx", { lastModified: began }) } as FileSystemFileHandle;
    localStorage.setItem("amc-sent", JSON.stringify([{ name: "sent.xlsx", size: 1, lastModified: began, period: open.period, intake_id: open.id }]));
    const folder: FolderAccess = { state: async () => "ready", choose: async () => undefined, list: async () => [handle, partial, old, sent], clear: async () => 0 };
    const upload = vi.fn().mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
    const api = apiFake({ upload });
    const { result } = renderHook(() => usePanelState(api, folder, options));
    await flush();
    await act(async () => result.current[1].start(item));
    input = new File(["xx"], "stable.xlsx", { lastModified: Date.now() });
    await act(async () => vi.advanceTimersByTimeAsync(2000));
    expect(upload).not.toHaveBeenCalled();
    await act(async () => vi.advanceTimersByTimeAsync(2000));
    expect(upload).toHaveBeenCalledTimes(1);
    expect(partialRead).not.toHaveBeenCalled();
    act(() => result.current[1].stop());
    await act(async () => vi.advanceTimersByTimeAsync(4000));
    expect(upload).toHaveBeenCalledTimes(1);
  });

  it("does not start looking after stop was pressed during intake creation", async () => {
    let release: ((value: Intake) => void) | undefined;
    const api = apiFake({ start: () => new Promise(resolve => { release = resolve; }) });
    const list = vi.fn().mockResolvedValue([]);
    const folder: FolderAccess = { state: async () => "ready", choose: async () => undefined, list, clear: async () => 0 };
    const { result } = renderHook(() => usePanelState(api, folder, options));
    await flush();
    await act(async () => result.current[1].openHouse(item));
    let request: Promise<void> | undefined;
    act(() => { request = result.current[1].start(item); });
    act(() => result.current[1].stop());
    await act(async () => { release?.(open); await request; });
    await act(async () => vi.advanceTimersByTimeAsync(4000));
    expect(result.current[0].collecting).toBe(false);
    expect(list).not.toHaveBeenCalled();
  });

  it("retains all drops when start fails and retries only the named pending file", async () => {
    let available = false;
    const upload = vi.fn().mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
    const api = apiFake({ start: async () => { if (!available) throw new PanelApiError(0, null); return open; }, upload });
    const { result } = renderHook(() => usePanelState(api, null, options));
    await flush();
    await act(async () => result.current[1].openHouse(item));
    await act(async () => result.current[1].dropFiles([new File(["x"], "first.xlsx"), new File(["x"], "second.xlsx")]));
    await act(async () => result.current[1].sendWaiting());
    expect(result.current[0].notes).toEqual([{ kind: "send_failed", name: "first.xlsx" }, { kind: "send_failed", name: "second.xlsx" }]);
    available = true;
    await act(async () => result.current[1].retry("second.xlsx"));
    await flush();
    expect(upload.mock.calls.map(call => (call[1] as File).name)).toEqual(["second.xlsx"]);
    expect(result.current[0].notes).toEqual([{ kind: "send_failed", name: "first.xlsx" }]);
    await act(async () => result.current[1].sendWaiting());
    await flush();
    expect(upload.mock.calls.map(call => (call[1] as File).name)).toEqual(["second.xlsx", "first.xlsx"]);
  });
});

it("refreshes due after back, save and cancel while keeping the visible list", async () => {
  let release: ((value: typeof dueList) => void) | undefined;
  const due = vi.fn<PanelApi["due"]>().mockResolvedValueOnce(dueList).mockImplementation(() => new Promise(resolve => { release = resolve; }));
  const api = apiFake({ due });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  act(() => result.current[1].back());
  expect(result.current[0].due).toEqual(dueList);
  expect(due).toHaveBeenCalledTimes(2);
  await act(async () => release?.({ ...dueList, done: 9 }));
  expect(result.current[0].due?.done).toBe(9);
  await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
  await act(async () => result.current[1].saveNow());
  expect(due).toHaveBeenCalledTimes(3);
  await act(async () => result.current[1].cancel());
  expect(due).toHaveBeenCalledTimes(4);
});

it("repairs a missing due list and a failed intake load before sending", async () => {
  const due = vi.fn().mockRejectedValueOnce(new PanelApiError(0, null)).mockResolvedValue(dueList);
  const get = vi.fn().mockRejectedValueOnce(new PanelApiError(0, null)).mockResolvedValue(open);
  const start = vi.fn().mockResolvedValue(open);
  const upload = vi.fn().mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
  const api = apiFake({ due, get, start, upload });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: open.id }));
  await act(async () => result.current[1].dropFiles([new File(["x"], "repair.xlsx")]));
  await act(async () => result.current[1].sendWaiting());
  await flush();
  expect(due).toHaveBeenCalledTimes(2);
  expect(get).toHaveBeenCalledTimes(2);
  expect(start).not.toHaveBeenCalled();
  expect(upload).toHaveBeenCalledTimes(1);
  expect(result.current[0].offline).toBe(false);
});

it.each(["cancelled", "removed", "saved"] as const)("creates a fresh intake before dropping onto %s", async status => {
  const fresh = { ...open, id: 77 };
  const upload = vi.fn().mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: fresh });
  const start = vi.fn().mockResolvedValue(fresh);
  const api = apiFake({ get: async () => ({ ...open, status }), start, upload });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: open.id }));
  await act(async () => result.current[1].dropFiles([new File(["x"], "fresh.xlsx")]));
  await flush();
  expect(start).toHaveBeenCalledTimes(1);
  expect(upload.mock.calls[0][0]).toBe(77);
});

it("replaces the upload queue when start returns a different intake", async () => {
  const upload = vi.fn().mockRejectedValueOnce(new PanelApiError(0, null))
    .mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: { ...open, id: 77 } });
  const start = vi.fn().mockResolvedValueOnce(open).mockResolvedValue({ ...open, id: 77 });
  const api = apiFake({ upload, start });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse(item));
  await act(async () => result.current[1].dropFiles([new File(["x"], "old.xlsx")]));
  await flush();
  await act(async () => result.current[1].start(item));
  await act(async () => result.current[1].dropFiles([new File(["x"], "new.xlsx")]));
  await flush();
  expect(upload.mock.calls.map(call => call[0])).toEqual([open.id, 77, 77]);
  expect(upload.mock.calls.map(call => call[1].name)).toEqual(["old.xlsx", "old.xlsx", "new.xlsx"]);
});

it("shows file and local problems only after checking and clears resolved rejection notes", async () => {
  const check = vi.fn().mockResolvedValue(intakeReady);
  const api = apiFake({ get: async () => ({ ...open, files: intakeProblems.files }), check });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: open.id }));
  expect(result.current[0].screen).toBe("collect");
  await act(async () => result.current[1].dropFiles([new File(["x"], "bad.tmp")]));
  expect(result.current[0].notes).toContainEqual({ kind: "wrong_type", name: "bad.tmp" });
  expect(result.current[0].screen).toBe("collect");
  await act(async () => result.current[1].checkNow());
  expect(result.current[0].notes).toEqual([]);
  expect(result.current[0].screen).toBe("check");
});

it("remembers the first start across back and remount, and cancel forgets its sent rows", async () => {
  const began = Date.now();
  const input = new File(["x"], "resume.xlsx", { lastModified: began });
  const folder: FolderAccess = { state: async () => "ready", choose: async () => undefined,
    list: async () => [{ name: input.name, getFile: async () => input } as FileSystemFileHandle], clear: async () => 0 };
  const upload = vi.fn<PanelApi["upload"]>().mockImplementationOnce((_id, _file, _url, _progress, signal) => new Promise((_resolve, reject) => {
    signal?.addEventListener("abort", () => reject(new PanelApiError(0, null)));
  })).mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
  const api = apiFake({ upload });
  const first = renderHook(() => usePanelState(api, folder, options));
  await flush();
  await act(async () => first.result.current[1].start(item));
  await act(async () => vi.advanceTimersByTimeAsync(2000));
  expect(upload).toHaveBeenCalledTimes(1);
  act(() => first.result.current[1].back());
  first.unmount();
  vi.setSystemTime(began + 10_000);
  const next = renderHook(() => usePanelState(api, folder, options));
  await flush();
  await act(async () => next.result.current[1].start(item));
  await act(async () => vi.advanceTimersByTimeAsync(2000));
  expect(upload).toHaveBeenCalledTimes(2);
  expect(wasSent(input, open.period, open.id)).toBe(true);
  await act(async () => next.result.current[1].cancel());
  expect(wasSent(input, open.period, open.id)).toBe(false);
  expect(Object.values(JSON.parse(localStorage.getItem("amc-started") ?? "{}"))).toEqual([Date.now()]); // later downloads only
});

it("scans legacy sent rows and another intake's files again", async () => {
  const began = Date.now();
  const inputs = ["legacy.xlsx", "other.xlsx", "already.xlsx"].map(name => new File(["x"], name, { lastModified: began }));
  localStorage.setItem("amc-sent", JSON.stringify([
    { name: "legacy.xlsx", size: 1, lastModified: began, period: open.period },
    { name: "other.xlsx", size: 1, lastModified: began, period: open.period, intake_id: 99 },
    { name: "already.xlsx", size: 1, lastModified: began, period: open.period, intake_id: open.id },
  ]));
  const folder: FolderAccess = { state: async () => "ready", choose: async () => undefined,
    list: async () => inputs.map(input => ({ name: input.name, getFile: async () => input } as FileSystemFileHandle)), clear: async () => 0 };
  const upload = vi.fn().mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
  const api = apiFake({ upload });
  const { result } = renderHook(() => usePanelState(api, folder, options));
  await flush();
  await act(async () => result.current[1].start(item));
  await act(async () => vi.advanceTimersByTimeAsync(2000));
  expect(upload.mock.calls.map(call => call[1].name)).toEqual(["legacy.xlsx", "other.xlsx"]);
});

it("bounds stored start times and survives blocked storage", async () => {
  localStorage.setItem("amc-started", JSON.stringify(Object.fromEntries(Array.from({ length: 100 }, (_, n) => [`old:${n}`, n]))));
  const api = apiFake();
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].start(item));
  const rows = JSON.parse(localStorage.getItem("amc-started") ?? "{}");
  expect(Object.keys(rows)).toHaveLength(100);
  expect(rows["old:0"]).toBeUndefined();
  act(() => result.current[1].back());
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("full"); });
  await act(async () => result.current[1].start(item));
  expect(result.current[0].collecting).toBe(true);
});

it("preserves another tab's start times when starting and cancelling", async () => {
  const api = apiFake();
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  localStorage.setItem("amc-started", JSON.stringify({ "2026-12-31:holdings:Other": 1 }));
  await act(async () => result.current[1].start(item));
  const rows = JSON.parse(localStorage.getItem("amc-started") ?? "{}");
  expect(Object.keys(rows)).toHaveLength(2);
  localStorage.setItem("amc-started", JSON.stringify({ ...rows, "2026-12-31:holdings:Another": 2 }));
  await act(async () => result.current[1].cancel());
  expect(JSON.parse(localStorage.getItem("amc-started") ?? "{}")).toMatchObject({
    "2026-12-31:holdings:Other": 1, "2026-12-31:holdings:Another": 2,
  });
});

it("tracks folder permission, resumes looking after choosing and clears the last saved folder after back", async () => {
  let permission: "ask" | "ready" = "ask";
  const input = new File(["x"], "saved.xlsx", { lastModified: Date.now() });
  const handle = { name: input.name, getFile: async () => input } as FileSystemFileHandle;
  const choose = vi.fn(async () => { permission = "ready"; });
  const list = vi.fn().mockResolvedValue([handle]);
  const clear = vi.fn(async () => { list.mockResolvedValue([]); return 1; });
  const folder: FolderAccess = { state: async () => permission, choose, list, clear };
  const api = apiFake();
  const { result } = renderHook(() => usePanelState(api, folder, { ...options, subfolder: () => "2026-12/Test" }));
  await flush();
  expect(result.current[0].folderState).toBe("ask");
  await act(async () => result.current[1].start(item));
  await act(async () => result.current[1].chooseFolder(true));
  expect(result.current[0].folderState).toBe("ready");
  expect(choose).toHaveBeenCalledWith(true);
  await act(async () => vi.advanceTimersByTimeAsync(2000));
  rememberSent(input, open.period, open.id);
  await act(async () => result.current[1].saveNow());
  expect(result.current[0].folderFiles).toBe(1);
  act(() => result.current[1].back());
  await act(async () => expect(result.current[1].clearFolder()).resolves.toBe(1));
  expect(clear).toHaveBeenCalledWith("2026-12/Test");
  expect(result.current[0].folderFiles).toBe(0);
  choose.mockRejectedValueOnce(new DOMException("closed", "AbortError"));
  await act(async () => result.current[1].chooseFolder());
  expect(result.current[0].folderState).toBe("ready");
});

it("keeps checking when an older upload answers open", async () => {
  let release: ((value: Awaited<ReturnType<PanelApi["upload"]>>) => void) | undefined;
  const api = apiFake({ upload: () => new Promise(resolve => { release = resolve; }), check: async () => ({ ...open, status: "checking" }) });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse(item));
  await act(async () => result.current[1].dropFiles([new File(["x"], "late.zip")]));
  await act(async () => result.current[1].checkNow());
  await act(async () => release?.({ duplicate: false, file: intakeCollecting.files[0], intake: { ...open, files: intakeCollecting.files } }));
  expect(result.current[0].intake?.status).toBe("checking");
  expect(result.current[0].intake?.files).toEqual(intakeCollecting.files);
});

it("stops collection and uploads on 401, preserves waiting files and keeps polling", async () => {
  const upload = vi.fn().mockRejectedValueOnce(new PanelApiError(401, "key_invalid"))
    .mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: { ...open, waiting: true } });
  const get = vi.fn().mockResolvedValue({ ...open, waiting: true });
  const api = apiFake({ upload, get, start: async () => ({ ...open, waiting: true }) });
  const list = vi.fn().mockResolvedValue([]);
  const folder: FolderAccess = { state: async () => "ready", choose: async () => undefined, list, clear: async () => 0 };
  const { result } = renderHook(() => usePanelState(api, folder, options));
  await flush();
  await act(async () => result.current[1].start(item));
  await act(async () => result.current[1].dropFiles([new File(["x"], "first.xlsx"), new File(["x"], "second.xlsx")]));
  await flush();
  expect(result.current[0].keyInvalid).toBe(true);
  expect(result.current[0].collecting).toBe(false);
  expect(upload).toHaveBeenCalledTimes(1);
  const looks = list.mock.calls.length;
  await act(async () => vi.advanceTimersByTimeAsync(2000));
  expect(get).toHaveBeenCalledTimes(1);
  expect(list).toHaveBeenCalledTimes(looks);
  await act(async () => result.current[1].sendWaiting());
  await flush();
  expect(upload.mock.calls.map(call => call[1].name)).toEqual(["first.xlsx", "first.xlsx", "second.xlsx"]);
});

it("holds one browser collector lock and lets a blocked tab try again after release", async () => {
  let held = false;
  vi.stubGlobal("navigator", { locks: { request: async (_name: string, _options: { ifAvailable: boolean }, callback: (lock: object | null) => Promise<void>) => {
    if (held) return callback(null);
    held = true;
    try { await callback({}); } finally { held = false; }
  } } });
  const api = apiFake();
  const first = renderHook(() => usePanelState(api, null, options));
  const second = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => first.result.current[1].start(item));
  await act(async () => second.result.current[1].start(item));
  expect(first.result.current[0].collecting).toBe(true);
  expect(second.result.current[0].collecting).toBe(false);
  expect(second.result.current[0].busyElsewhere).toBe(true);
  act(() => first.result.current[1].stop());
  await flush();
  await act(async () => second.result.current[1].start(item));
  expect(second.result.current[0].collecting).toBe(true);
  expect(second.result.current[0].busyElsewhere).toBe(false);
});

it("does not restore cancelled sent rows when an aborted upload answers late", async () => {
  let release: ((value: Awaited<ReturnType<PanelApi["upload"]>>) => void) | undefined;
  const input = new File(["x"], "cancelled.xlsx");
  const api = apiFake({ upload: () => new Promise(resolve => { release = resolve; }) });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse(item));
  await act(async () => result.current[1].dropFiles([input]));
  await act(async () => result.current[1].cancel());
  await act(async () => release?.({ duplicate: false, file: intakeCollecting.files[0], intake: open }));
  expect(wasSent(input, open.period, open.id)).toBe(false);
});

it("keeps collecting after a local rejection until a check result is ready", async () => {
  const api = apiFake();
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: open.id }));
  await act(async () => result.current[1].dropFiles([new File(["x"], "rejected.tmp")]));
  expect(result.current[0].screen).toBe("collect");
  expect(result.current[0].notes).toContainEqual({ kind: "wrong_type", name: "rejected.tmp" });
});

it("never checks by itself while a file failed, and keeps its note through a check", async () => {
  const check = vi.fn().mockResolvedValue(intakeReady);
  const api = apiFake({ check, get: async () => ({ ...open, missing_labels: ["One"] }), upload: async () => { throw new PanelApiError(500, null); } });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
  await act(async () => result.current[1].dropFiles([new File(["x"], "b.xlsx")]));
  await flush();
  act(() => result.current[1].markClosed("One"));
  await flush();
  expect(check).not.toHaveBeenCalled();
  await act(async () => result.current[1].checkNow());
  expect(result.current[0].notes).toContainEqual({ kind: "send_failed", name: "b.xlsx" });
  expect(result.current[0].screen).toBe("problems");
});

it("sends a failed file again when it is dropped again", async () => {
  const upload = vi.fn<PanelApi["upload"]>().mockRejectedValueOnce(new PanelApiError(500, null))
    .mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
  const api = apiFake({ upload });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
  const file = new File(["x"], "a.xlsx", { lastModified: 5 });
  await act(async () => result.current[1].dropFiles([file]));
  await flush();
  await act(async () => result.current[1].dropFiles([file]));
  await flush();
  expect(upload).toHaveBeenCalledTimes(2);
  expect(result.current[0].notes).toEqual([]);
});

it("keeps unsent drops of a house when another one is opened", async () => {
  const sent: [number, string][] = [];
  const api = apiFake({
    get: async id => ({ ...open, id }),
    upload: async (id, file) => {
      if (sent.length === 0 && id === 42) { sent.push([id, "failed"]); throw new PanelApiError(500, null); }
      sent.push([id, file.name]);
      return { duplicate: false, file: intakeCollecting.files[0], intake: { ...open, id } };
    },
  });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  const first = { ...item, intake_id: 42 };
  await act(async () => result.current[1].openHouse(first));
  await act(async () => result.current[1].dropFiles([new File(["x"], "a.xlsx")]));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, amc_name: "Other Fund", intake_id: 43 }));
  await flush();
  expect(result.current[0].notes).toEqual([]);
  await act(async () => result.current[1].openHouse(first));
  expect(result.current[0].notes).toEqual([{ kind: "send_failed", name: "a.xlsx" }]);
  await act(async () => result.current[1].sendWaiting());
  await flush();
  expect(sent).toEqual([[42, "failed"], [42, "a.xlsx"]]);
});

it("in the shared folder never gives a house the files of another one", async () => {
  const sent: [number, string][] = [];
  const files: File[] = [];
  const folder: FolderAccess = { state: async () => "ready", choose: async () => undefined, clear: async () => 0,
    list: async () => files.map(file => ({ name: file.name, getFile: async () => file }) as unknown as FileSystemFileHandle) };
  const other = { ...item, amc_name: "Other Fund", short_name: "Other" };
  const api = apiFake({
    start: async (_kind, amc) => ({ ...open, amc_name: amc, id: amc === other.amc_name ? 43 : 42 }),
    upload: async (id, file) => { sent.push([id, file.name]); return { duplicate: false, file: intakeCollecting.files[0], intake: { ...open, id } }; },
  });
  const { result } = renderHook(() => usePanelState(api, folder, options));
  await flush();
  await act(async () => result.current[1].start(item));
  await flush();
  act(() => result.current[1].back());
  await act(async () => vi.advanceTimersByTimeAsync(1000));
  await act(async () => result.current[1].start(other));
  await act(async () => vi.advanceTimersByTimeAsync(1000));
  files.push(new File(["x"], "other.xlsx", { lastModified: Date.now() }));
  await act(async () => vi.advanceTimersByTimeAsync(6000));
  await flush();
  act(() => result.current[1].back());
  await act(async () => vi.advanceTimersByTimeAsync(1000));
  await act(async () => result.current[1].start(item));
  await act(async () => vi.advanceTimersByTimeAsync(8000));
  await flush();
  expect(sent).toEqual([[43, "other.xlsx"]]);
});

it("goes on sending when a cancel did not reach the server, and drops everything when it did", async () => {
  const upload = vi.fn<PanelApi["upload"]>().mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
  const cancel = vi.fn<PanelApi["cancel"]>().mockRejectedValueOnce(new PanelApiError(0, null)).mockResolvedValue(undefined);
  const api = apiFake({ upload, cancel });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  const opened = { ...item, intake_id: 42 };
  await act(async () => result.current[1].openHouse(opened));
  await act(async () => result.current[1].dropFiles([new File(["x"], "a.xlsx")]));
  await flush();
  await act(async () => result.current[1].cancel());
  await act(async () => result.current[1].dropFiles([new File(["xy"], "b.xlsx")]));
  await flush();
  expect(upload).toHaveBeenCalledTimes(2);
  upload.mockRejectedValue(new PanelApiError(500, null));
  await act(async () => result.current[1].dropFiles([new File(["xyz"], "c.xlsx")]));
  await flush();
  await act(async () => result.current[1].cancel());
  await act(async () => result.current[1].openHouse(opened));
  expect(result.current[0].notes).toEqual([]);
});

it("a good answer after signing in again ends the invalid key", async () => {
  const start = vi.fn<PanelApi["start"]>().mockRejectedValueOnce(new PanelApiError(401, null)).mockResolvedValue(open);
  const api = apiFake({ start });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].start(item));
  expect(result.current[0].keyInvalid).toBe(true);
  await act(async () => result.current[1].sendWaiting());
  expect(result.current[0].keyInvalid).toBe(false);
  await act(async () => result.current[1].start(item));
  expect(result.current[0].collecting).toBe(true);
});

it("a double click on Start still collects", async () => {
  let held = false;
  vi.stubGlobal("navigator", { locks: { request: async (_name: string, _options: { ifAvailable: boolean }, callback: (lock: object | null) => Promise<void>) => {
    if (held) return callback(null);
    held = true;
    try { await callback({}); await Promise.resolve(); } finally { held = false; }
  } } });
  const api = apiFake();
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse(item));
  await act(async () => { void result.current[1].start(item); await result.current[1].start(item); });
  await flush();
  expect(result.current[0].collecting).toBe(true);
  expect(result.current[0].busyElsewhere).toBe(false);
});

const late: Intake = { ...intakeReady, status: "needs_look", files: [intakeReady.files[0], { ...intakeReady.files[0], name: "late.xlsx", sha256: "b".repeat(64), result: "received" }] };

it("checks once more when a file arrived during the check, instead of offering a save the server refuses", async () => {
  const check = vi.fn().mockResolvedValueOnce(late).mockResolvedValue(intakeReady);
  const api = apiFake({ check });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
  await act(async () => result.current[1].checkNow());
  await flush();
  expect(check).toHaveBeenCalledTimes(2);
  expect(result.current[0].screen).toBe("check");
});

it("does not check in a circle when the late file stays unchecked", async () => {
  const check = vi.fn().mockResolvedValue(late);
  const api = apiFake({ check });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
  await act(async () => result.current[1].checkNow());
  await flush(); await flush();
  expect(check).toHaveBeenCalledTimes(2);
  expect(result.current[0].screen).toBe("collect");
});

it("never saves a check that is not the one on the screen", async () => {
  const newer: Intake = { ...intakeReady, result: { ...intakeReady.result!, checked_at: "2026-12-23T09:00:00+05:30", matched: 3 } };
  const get = vi.fn().mockResolvedValueOnce(intakeReady).mockResolvedValue(newer);
  const save = vi.fn().mockResolvedValue({ ...newer, status: "saved" });
  const api = apiFake({ get, save });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
  await act(async () => result.current[1].saveNow());
  expect(save).not.toHaveBeenCalled();
  expect(result.current[0].intake?.result?.matched).toBe(3);
  await act(async () => result.current[1].saveNow());
  expect(save).toHaveBeenCalledTimes(1);
});

it("reads the due list again when a queued save has ended, and forgets this house's start time", async () => {
  const due = vi.fn().mockResolvedValue(dueList);
  const get = vi.fn().mockResolvedValue(intakeReady);
  const api = apiFake({ due, get, save: async () => ({ ...intakeReady, status: "checking" }) });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  localStorage.setItem("amc-started", JSON.stringify({ [`${intakeReady.period}:${intakeReady.kind}:${intakeReady.amc_name}`]: 1 }));
  await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
  await act(async () => result.current[1].saveNow());
  const before = due.mock.calls.length;
  get.mockResolvedValue({ ...intakeReady, status: "saved" });
  await act(async () => vi.advanceTimersByTimeAsync(2000));
  expect(due).toHaveBeenCalledTimes(before + 1);
  expect(Object.values(JSON.parse(localStorage.getItem("amc-started") ?? "{}"))).toEqual([Date.now()]);
});

it("shows a refused action, reads the server's state and lets the button be pressed again", async () => {
  const save = vi.fn().mockRejectedValueOnce(new PanelApiError(503, null)).mockRejectedValueOnce(new PanelApiError(409, "check_out_of_date"))
    .mockResolvedValue({ ...intakeReady, status: "saved" });
  const api = apiFake({ get: async () => intakeReady, save });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse({ ...item, intake_id: 42 }));
  await act(async () => result.current[1].saveNow());
  expect(result.current[0]).toMatchObject({ offline: true, error: false, failures: 1 });
  await act(async () => result.current[1].saveNow());
  expect(result.current[0]).toMatchObject({ error: true, failures: 2, screen: "check" });
  await act(async () => result.current[1].saveNow());
  expect(result.current[0]).toMatchObject({ error: false, screen: "saved" });
});

it.each([["holdings", ["a.xlsx", "c.zip"]], ["factsheet", ["b.pdf"]]] as const)("a look for %s takes only its own file types", async (kind, want) => {
  const upload = vi.fn().mockResolvedValue({ duplicate: false, file: intakeCollecting.files[0], intake: open });
  const files = ["a.xlsx", "b.pdf", "c.zip"].map(name => new File(["x"], name, { lastModified: Date.now() + 1000 }));
  const folder: FolderAccess = { state: async () => "ready", choose: async () => undefined, clear: async () => 0,
    list: async () => files.map(file => ({ name: file.name, getFile: async () => file }) as unknown as FileSystemFileHandle) };
  const api = apiFake({ upload });
  const { result } = renderHook(() => usePanelState(api, folder, options));
  await flush();
  await act(async () => result.current[1].start({ ...item, kind }));
  await act(async () => vi.advanceTimersByTimeAsync(4000));
  await flush();
  expect(upload.mock.calls.map(call => call[1].name)).toEqual(want);
});

it("keeps dropped files that were not sent when the panel is built anew", async () => {
  const api = apiFake({ upload: async () => { throw new PanelApiError(0, null); } });
  const first = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => first.result.current[1].openHouse(item));
  await act(async () => first.result.current[1].dropFiles([new File(["x"], "kept.xlsx")]));
  await flush();
  first.unmount();
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].openHouse(item));
  expect(result.current[0].notes).toContainEqual({ kind: "send_failed", name: "kept.xlsx" });
});

it.each(["save", "cancel"] as const)("a house left open does not take the files of one collected after it that ended with %s", async way => {
  const sent: [number, string][] = [];
  const files: File[] = [];
  const folder: FolderAccess = { state: async () => "ready", choose: async () => undefined, clear: async () => 0,
    list: async () => files.map(file => ({ name: file.name, getFile: async () => file }) as unknown as FileSystemFileHandle) };
  const other = { ...item, amc_name: "Other Fund", short_name: "Other" };
  const ready = { ...intakeReady, id: 43, amc_name: other.amc_name };
  const api = apiFake({
    get: async id => id === 43 ? ready : { ...open, id },
    start: async (_kind, amc) => amc === other.amc_name ? { ...open, id: 43, amc_name: amc } : { ...open, id: 42, amc_name: amc },
    upload: async (id, file) => { sent.push([id, file.name]); return { duplicate: false, file: intakeCollecting.files[0], intake: id === 43 ? ready : open }; },
    save: async () => ({ ...ready, status: "saved" }),
  });
  const { result } = renderHook(() => usePanelState(api, folder, options));
  await flush();
  await act(async () => result.current[1].start(item));
  await act(async () => vi.advanceTimersByTimeAsync(1000));
  await act(async () => result.current[1].start(other));
  files.push(new File(["x"], "other.xlsx", { lastModified: Date.now() + 500 }));
  await act(async () => vi.advanceTimersByTimeAsync(6000));
  await flush();
  expect(sent).toEqual([[43, "other.xlsx"]]);
  await act(async () => way === "save" ? result.current[1].saveNow() : result.current[1].cancel());
  await act(async () => vi.advanceTimersByTimeAsync(1000));
  await act(async () => result.current[1].start(item));
  await act(async () => vi.advanceTimersByTimeAsync(8000));
  await flush();
  expect(sent).toEqual([[43, "other.xlsx"]]);
});

it("takes the error line away when Start works the second time", async () => {
  const start = vi.fn().mockRejectedValueOnce(new PanelApiError(500, null)).mockResolvedValue(open);
  const api = apiFake({ start });
  const { result } = renderHook(() => usePanelState(api, null, options));
  await flush();
  await act(async () => result.current[1].start(item));
  expect(result.current[0].error || result.current[0].offline).toBe(true);
  await act(async () => result.current[1].start(item));
  expect(result.current[0]).toMatchObject({ error: false, offline: false, collecting: true });
});
