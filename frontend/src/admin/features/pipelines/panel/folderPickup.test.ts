import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { folderAccess, rememberSent, wasSent } from "./folderPickup";

beforeEach(() => localStorage.clear());
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("folder pickup", () => {
  it("is unavailable without the directory picker", () => {
    vi.stubGlobal("showDirectoryPicker", undefined);
    expect(folderAccess()).toBeNull();
  });

  it("asks only from choose, lists direct files, and deletes only a sent identity", async () => {
    const known = new File(["x"], "known.xlsx", { lastModified: 3 });
    const unknown = new File(["x"], "unknown.xlsx", { lastModified: 4 });
    const changed = new File(["xx"], "known.xlsx", { lastModified: 5 });
    let permission: PermissionState = "prompt";
    const requestPermission = vi.fn(async () => { permission = "granted"; return permission; });
    const removeEntry = vi.fn(async () => undefined);
    const directory = {
      kind: "directory", name: "Unifolio", queryPermission: async () => permission, requestPermission,
      getDirectoryHandle: async (name: string) => {
        if (name === "missing") throw new DOMException("missing", "NotFoundError");
        return directory;
      },
      async *values() {
        for (const input of [known, unknown, changed]) yield { kind: "file", name: input.name, getFile: async () => input };
        yield { kind: "directory", name: "leave-this" };
      },
      removeEntry,
    };
    const picker = vi.fn(async () => directory);
    vi.stubGlobal("indexedDB", undefined);
    vi.stubGlobal("showDirectoryPicker", picker);
    const folder = folderAccess();
    expect(await folder?.state()).toBe("none");
    await folder?.choose();
    expect(picker).toHaveBeenCalledWith({ id: "unifolio", mode: "readwrite", startIn: "downloads" });
    expect(await folder?.state()).toBe("ask");
    expect(requestPermission).not.toHaveBeenCalled();
    await folder?.choose();
    expect(await folder?.state()).toBe("ready");
    expect(picker).toHaveBeenCalledTimes(1);
    expect((await folder?.list("2026-12/Example"))?.length).toBe(3);
    expect(await folder?.list("missing")).toEqual([]);
    rememberSent(known, "2026-12-31");
    expect(await folder?.clear("")).toBe(1);
    expect(removeEntry).toHaveBeenCalledExactlyOnceWith("known.xlsx");
  });

  it("caps stored sent identities and tolerates blocked storage", () => {
    for (let n = 0; n < 501; n++) rememberSent(new File(["x"], `${n}.xlsx`, { lastModified: n }), "2026-12-31");
    const rows: unknown[] = JSON.parse(localStorage.getItem("amc-sent") ?? "[]");
    expect(rows).toHaveLength(500);
    expect(rows[0]).toMatchObject({ name: "1.xlsx" });
    const input = new File(["x"], "blocked.xlsx", { lastModified: 999 });
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("blocked"); });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("full"); });
    expect(() => rememberSent(input, "2026-12-31")).not.toThrow();
    expect(wasSent(input, "2026-12-31")).toBe(true);
  });

  it("restores the IndexedDB handle without asking for permission on load", async () => {
    let saved: unknown;
    const requestPermission = vi.fn(async () => "granted");
    const handle = { queryPermission: async () => "prompt", requestPermission };
    const database = {
      objectStoreNames: { contains: () => true }, close: () => undefined,
      transaction: () => {
        const tx = {
          oncomplete: null as (() => void) | null,
          onerror: null as (() => void) | null,
          onabort: null as (() => void) | null,
          objectStore: () => ({
            get: () => operation(saved),
            put: (value: unknown) => { saved = value; return operation(value); },
          }),
        };
        function operation(value: unknown) {
          const request = { result: value, onsuccess: null as (() => void) | null };
          queueMicrotask(() => { request.onsuccess?.(); tx.oncomplete?.(); });
          return request;
        }
        return tx;
      },
    };
    vi.stubGlobal("indexedDB", { open: () => {
      const request = { result: database, onsuccess: null as (() => void) | null,
        onerror: null as (() => void) | null, onblocked: null as (() => void) | null, onupgradeneeded: null as (() => void) | null };
      queueMicrotask(() => request.onsuccess?.());
      return request;
    } });
    const picker = vi.fn(async () => handle);
    vi.stubGlobal("showDirectoryPicker", picker);
    await folderAccess()?.choose();
    const reopened = folderAccess();
    expect(await reopened?.state()).toBe("ask");
    expect(requestPermission).not.toHaveBeenCalled();
    await reopened?.choose();
    expect(requestPermission).toHaveBeenCalledExactlyOnceWith({ mode: "readwrite" });
    expect(picker).toHaveBeenCalledTimes(1);
  });
});
