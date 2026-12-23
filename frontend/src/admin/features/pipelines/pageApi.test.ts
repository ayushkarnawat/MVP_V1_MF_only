import { afterEach, expect, it, vi } from "vitest";
import * as api from "./pageApi";
afterEach(() => vi.unstubAllGlobals());
it("uses Admin paths, JSON bodies and a 204 revoke", async () => {
  const fetcher = vi.fn(async (_url: RequestInfo | URL, init?: RequestInit) => init?.method === "DELETE" ? new Response(null, { status: 204 }) : Response.json([]));
  vi.stubGlobal("fetch", fetcher);
  await api.history("2026-11-30"); await api.remove(42, "Wrong month"); await api.devices(); await api.connect("Test browser"); await api.revoke("device-test");
  expect(fetcher.mock.calls.map(([url]) => url)).toEqual(["/admin/api/pipelines/intakes?period=2026-11-30", "/admin/api/pipelines/intakes/42/remove", "/admin/api/pipelines/collectors", "/admin/api/pipelines/collectors", "/admin/api/pipelines/collectors/device-test"]);
  expect(fetcher.mock.calls[1][1]?.body).toBe('{"reason":"Wrong month"}'); expect(fetcher.mock.calls[3][1]?.body).toBe('{"name":"Test browser"}');
});
