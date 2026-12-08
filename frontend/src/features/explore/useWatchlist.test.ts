import * as React from "react";
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { UseWatchlistResult } from "./useWatchlist.props";
import type { WatchlistRow } from "./types";
import { exploreWatchlistCopy as copy } from "./exploreCopy";
import four from "./fixtures/watchlist_four.json";

const wire = vi.hoisted(() => ({ fetch: vi.fn(), invalidate: vi.fn() }));
vi.mock("@/lib/apiClient", async original => ({
  ...await original<typeof import("@/lib/apiClient")>(), cachedFetch: wire.fetch, invalidateApiCache: wire.invalidate,
}));
vi.mock("@/features/auth/session", () => ({ getToken: () => "synthetic-token" }));
let useWatchlist: () => UseWatchlistResult;
let api: typeof import("./api");
let serverRows: WatchlistRow[];
let writeGate: Promise<void> | null;
let rejectWrite: boolean;
const response = (value: unknown) => new Response(JSON.stringify(value), { status: 200 });
beforeEach(async () => {
  vi.resetModules();
  vi.doMock("react", () => React);
  wire.fetch.mockReset(); wire.invalidate.mockReset();
  serverRows = structuredClone(four.rows.slice(0, 1)); writeGate = null; rejectWrite = false;
  wire.fetch.mockImplementation(async (url: string, options?: RequestInit) => {
    if (!options?.method || options.method === "GET") return response({ ...four, rows: serverRows });
    if (writeGate) await writeGate;
    if (rejectWrite) throw new Error("write failed");
    const id = url.split("/").at(-1)!;
    if (options.method === "DELETE") { serverRows = serverRows.filter(row => row.scheme_id !== id); return new Response(null, { status: 204 }); }
    const body = JSON.parse(String(options.body)) as { alerts?: boolean };
    let row = serverRows.find(row => row.scheme_id === id);
    if (!row) { row = { ...four.rows[2], scheme_id: id }; serverRows.push(row); }
    if (body.alerts !== undefined) row.alerts = body.alerts;
    return response({ scheme_id: id, added_at: row.added_at, alerts: row.alerts });
  });
  api = await import("./api");
  vi.spyOn(api, "getWatchlist"); vi.spyOn(api, "putWatchlist"); vi.spyOn(api, "deleteWatchlist");
  useWatchlist = (await import("./useWatchlist")).useWatchlist;
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
async function ready() {
  const mounted = renderHook(() => useWatchlist());
  await waitFor(() => expect(mounted.result.current.status).toBe("ready"));
  return mounted;
}
it("reads once for all subscribers on the page and keeps their membership shared", async () => {
  const { result } = renderHook(() => [useWatchlist(), useWatchlist()] as const);
  expect(result.current[0].status).toBe("loading");
  await waitFor(() => expect(result.current[0].status).toBe("ready"));
  expect(api.getWatchlist).toHaveBeenCalledTimes(1);
  expect(result.current[0].has(four.rows[0].scheme_id)).toBe(true);
  expect(result.current[1].rows).toEqual(result.current[0].rows);
});
it("adds with no alerts body flag and reads the list once after the write", async () => {
  const { result } = await ready();
  await act(async () => { await result.current.add(four.rows[2].scheme_id); });
  expect(api.putWatchlist).toHaveBeenCalledTimes(1);
  expect(vi.mocked(api.putWatchlist).mock.calls[0][0]).toBe(four.rows[2].scheme_id);
  expect(vi.mocked(api.putWatchlist).mock.calls[0][1]).toBeUndefined();
  const put = wire.fetch.mock.calls.find(([, options]) => options?.method === "PUT")!;
  expect(JSON.parse(String(put[1].body))).toEqual({});
  expect(api.getWatchlist).toHaveBeenCalledTimes(2);
  expect(result.current.has(four.rows[2].scheme_id)).toBe(true);
  expect(wire.invalidate).toHaveBeenCalledOnce();
});
it("sends an explicit add alerts preference", async () => {
  const { result } = await ready();
  await act(async () => { await result.current.add(four.rows[2].scheme_id, false); });
  expect(api.putWatchlist).toHaveBeenCalledExactlyOnceWith(four.rows[2].scheme_id, false);
  const put = wire.fetch.mock.calls.find(([, options]) => options?.method === "PUT")!;
  expect(JSON.parse(String(put[1].body))).toEqual({ alerts: false });
});
it("changes alerts optimistically with exactly the alerts body and rereads after success", async () => {
  const { result } = await ready();
  let release!: () => void;
  writeGate = new Promise<void>(resolve => { release = resolve; });
  let operation!: Promise<void>;
  act(() => { operation = result.current.setAlerts(four.rows[0].scheme_id, false); });
  expect(result.current.rows[0].alerts).toBe(false);
  expect(api.getWatchlist).toHaveBeenCalledTimes(1);
  release(); await act(async () => { await operation; });
  expect(api.putWatchlist).toHaveBeenCalledExactlyOnceWith(four.rows[0].scheme_id, false);
  const put = wire.fetch.mock.calls.find(([, options]) => options?.method === "PUT")!;
  expect(JSON.parse(String(put[1].body))).toEqual({ alerts: false });
  expect(api.getWatchlist).toHaveBeenCalledTimes(2);
});
it("removes optimistically then rereads exactly once", async () => {
  const { result } = await ready();
  let release!: () => void; writeGate = new Promise<void>(resolve => { release = resolve; });
  let operation!: Promise<void>;
  act(() => { operation = result.current.remove(four.rows[0].scheme_id); });
  expect(result.current.has(four.rows[0].scheme_id)).toBe(false);
  release(); await act(async () => { await operation; });
  expect(api.deleteWatchlist).toHaveBeenCalledExactlyOnceWith(four.rows[0].scheme_id);
  expect(api.getWatchlist).toHaveBeenCalledTimes(2);
  expect(wire.invalidate).toHaveBeenCalledOnce();
});
it.each(["add", "remove", "setAlerts"] as const)("reverts a failed optimistic %s and exposes the approved error", async action => {
  const { result } = await ready();
  let release!: () => void; writeGate = new Promise<void>(resolve => { release = resolve; }); rejectWrite = true;
  const before = structuredClone(result.current.rows);
  const id = action === "add" ? four.rows[2].scheme_id : four.rows[0].scheme_id;
  let operation!: Promise<void>;
  act(() => { operation = action === "setAlerts" ? result.current.setAlerts(id, false) : result.current[action](id); });
  if (action === "setAlerts") expect(result.current.rows[0].alerts).toBe(false);
  else expect(result.current.has(id)).toBe(action === "add");
  release(); await act(async () => { await operation.catch(() => {}); });
  expect(result.current.rows).toEqual(before);
  expect(result.current.error).toBe(copy.error);
});
it("retries a failed initial read", async () => {
  wire.fetch.mockRejectedValueOnce(new Error("read failed"));
  const { result } = renderHook(() => useWatchlist());
  await waitFor(() => expect(result.current.status).toBe("error"));
  act(() => result.current.retry());
  await waitFor(() => expect(result.current.status).toBe("ready"));
  expect(api.getWatchlist).toHaveBeenCalledTimes(2);
});
it("preserves unavailable as a distinct read state", async () => {
  wire.fetch.mockResolvedValueOnce(response({ status: "unavailable", reason: "not_computed_yet" }));
  const { result } = renderHook(() => useWatchlist());
  await waitFor(() => expect(result.current.status).toBe("unavailable"));
  expect(result.current.rows).toEqual([]);
});

it("publishes membership changes to every mounted subscriber", async () => {
  const { result } = renderHook(() => [useWatchlist(), useWatchlist()] as const);
  await waitFor(() => expect(result.current[0].status).toBe("ready"));
  await act(async () => { await result.current[0].remove(four.rows[0].scheme_id); });
  expect(result.current[1].has(four.rows[0].scheme_id)).toBe(false);
  expect(result.current[1].rows).toEqual(result.current[0].rows);
  expect(api.getWatchlist).toHaveBeenCalledTimes(2);
});

it("drops the cached list when the last subscriber unmounts so the next mount reads fresh", async () => {
  const first = await ready();
  expect(first.result.current.has(four.rows[0].scheme_id)).toBe(true);
  first.unmount();
  serverRows = structuredClone(four.rows.slice(1, 2));
  const { result } = renderHook(() => useWatchlist());
  expect(result.current.status).toBe("loading");
  expect(result.current.rows).toEqual([]);
  await waitFor(() => expect(result.current.status).toBe("ready"));
  expect(api.getWatchlist).toHaveBeenCalledTimes(2);
  expect(result.current.has(four.rows[0].scheme_id)).toBe(false);
  expect(result.current.has(four.rows[1].scheme_id)).toBe(true);
});
it("reads with the member scope in member view", async () => {
  const { ScopeContext } = await import("@/shell/scope/ScopeContext");
  const wrapper = ({ children }: { children: React.ReactNode }) => React.createElement(ScopeContext.Provider, { value: { viewMode: "member", memberId: "m-1" } as never }, children);
  const mounted = renderHook(() => useWatchlist(), { wrapper });
  await waitFor(() => expect(mounted.result.current.status).toBe("ready"));
  expect(wire.fetch.mock.calls[0][0]).toContain("/explore/watchlist?scope=m-1");
});
