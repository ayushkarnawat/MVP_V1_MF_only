import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import * as session from "../auth/session";
import * as api from "./api";
import growth from "./fixtures/growth.json";
import returns from "./fixtures/returns.json";

beforeEach(() => { invalidateApiCache(); vi.spyOn(session, "getToken").mockReturnValue("test-token"); });
afterEach(() => { invalidateApiCache(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
for (const { path, body, call } of [
  { path: "growth", body: growth, call: (id: string, signal?: AbortSignal) => api.getFundGrowth(id, undefined, signal) },
  { path: "returns", body: returns, call: (id: string, signal?: AbortSignal) => api.getFundReturns(id, signal) },
]) {
  it(`${path} encodes the id, omits undefined queries, and forwards auth and cancellation`, async () => {
    const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(body)); vi.stubGlobal("fetch", fetcher);
    const signal = new AbortController().signal;
    expect(await call("a/b", signal)).toEqual(body);
    const [url, options] = fetcher.mock.calls[0]; const parsed = new URL(String(url));
    expect(parsed.pathname + parsed.search).toBe(`/explore/funds/a%2Fb/${path}`);
    expect(options?.signal).toBe(signal);
    expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer test-token");
    expect(options?.cache).not.toBe("no-store");
  });
  it(`${path} caches reference data`, async () => {
    const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(body)); vi.stubGlobal("fetch", fetcher);
    expect(await call("id")).toEqual(body); expect(await call("id")).toEqual(body); expect(fetcher).toHaveBeenCalledTimes(1);
  });
  it(`${path} propagates ApiError`, async () => {
    vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => Response.json({ detail: "Missing." }, { status: 404 })));
    const error = await call("missing").catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(ApiError); expect(error).toMatchObject({ status: 404 });
  });
}
it("growth adds a defined period and keeps its signal", async () => {
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(growth)); vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  await api.getFundGrowth("a/b", "5Y", signal);
  const [url, options] = fetcher.mock.calls[0]; const parsed = new URL(String(url));
  expect(parsed.pathname + parsed.search).toBe("/explore/funds/a%2Fb/growth?period=5Y"); expect(options?.signal).toBe(signal);
});
