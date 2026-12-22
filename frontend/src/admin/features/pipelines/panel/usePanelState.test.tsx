import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { dueList, intakeCollecting, intakeReady, intakeProblems } from "./fixtures";
import { PanelApiError, type PanelApi } from "./panelApi";
import type { FolderAccess } from "./folderPickup";
import type { Intake } from "./types";
import { usePanelState } from "./usePanelState";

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
beforeEach(() => { localStorage.clear(); vi.useFakeTimers(); vi.setSystemTime(new Date("2026-12-22T10:00:00Z")); });
afterEach(() => { cleanup(); vi.useRealTimers(); vi.restoreAllMocks(); });

describe("panel state", () => {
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
    const api = apiFake({ check: async () => ({ ...open, error: "check_stopped" }) });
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
    localStorage.setItem("amc-sent", JSON.stringify([{ name: "sent.xlsx", size: 1, lastModified: began, period: open.period }]));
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
