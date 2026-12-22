import { afterEach, expect, it, vi } from "vitest";
import { collectorStatus, connectCollector, COLLECTOR_ID } from "./connectCollector";
afterEach(() => { vi.unstubAllGlobals(); vi.useRealTimers(); });
it("times out both messages after five seconds", async () => {
  vi.useFakeTimers(); vi.stubGlobal("chrome", { runtime: { sendMessage: vi.fn() } });
  const status = collectorStatus(COLLECTOR_ID);
  const connection = connectCollector(COLLECTOR_ID, { base: "https://admin.example.test", id: "id", key: "test-key", name: "Test" });
  await vi.advanceTimersByTimeAsync(5000);
  expect(await status).toEqual({ installed: false, deviceId: null }); expect(await connection).toBe("not_installed");
});
it("reads only a confirmed device id", async () => {
  for (const [answer, expected] of [[{ ok: true, id: "id" }, { installed: true, deviceId: "id" }], [{ ok: true, id: null }, { installed: true, deviceId: null }], [{ ok: false, id: "id" }, { installed: false, deviceId: null }]] as const) {
    vi.stubGlobal("chrome", { runtime: { sendMessage: (_id: string, _message: unknown, callback: (answer: unknown) => void) => callback(answer) } });
    expect(await collectorStatus(COLLECTOR_ID)).toEqual(expected);
  }
});
