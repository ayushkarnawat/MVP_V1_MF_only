import { afterEach, describe, expect, it, vi } from "vitest";
import { intakeCollecting, dueList } from "./fixtures";
import { adminPanelApi, collectorPanelApi, PanelApiError } from "./panelApi";

afterEach(() => { vi.unstubAllGlobals(); vi.useRealTimers(); });

describe("panel transport", () => {
  it("sends admin cookies and encodes the period", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify(dueList)));
    vi.stubGlobal("fetch", fetcher);
    expect(await adminPanelApi().due("2026-12-31")).toEqual(dueList);
    expect(fetcher).toHaveBeenCalledWith("/admin/api/pipelines/due?period=2026-12-31", expect.objectContaining({ credentials: "same-origin" }));
  });

  it("sends the collector key only as a header and serializes start", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify(intakeCollecting)));
    vi.stubGlobal("fetch", fetcher);
    await collectorPanelApi("https://collector.example/", "test-key").start("holdings", "Example Fund", "2026-12-31", "extension");
    expect(fetcher).toHaveBeenCalledWith("https://collector.example/admin/api/collector/intakes", expect.objectContaining({
      credentials: "omit", headers: { Authorization: "Collector test-key", "Content-Type": "application/json" },
      body: JSON.stringify({ kind: "holdings", amc_name: "Example Fund", period: "2026-12-31", source: "extension" }),
    }));
  });

  it("exposes a text detail without leaking the collector key", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "key_invalid" }), { status: 401 })));
    await expect(collectorPanelApi("", "test-key").get(42)).rejects.toMatchObject({ status: 401, code: "key_invalid" });
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("test-key")));
    await expect(collectorPanelApi("", "test-key").get(42)).rejects.toMatchObject({ status: 0, code: null, message: "Request failed (0)" });
  });

  it("times out after 20 seconds without retrying", async () => {
    vi.useFakeTimers();
    const fetcher = vi.fn((_url: string, init: RequestInit) => new Promise<Response>((_resolve, reject) => {
      init.signal?.addEventListener("abort", () => reject(new Error("aborted")));
    }));
    vi.stubGlobal("fetch", fetcher);
    const request = adminPanelApi().get(42);
    const rejected = expect(request).rejects.toBeInstanceOf(PanelApiError);
    await vi.advanceTimersByTimeAsync(20_000);
    await rejected;
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it("uploads multipart by XHR, reports completion and supports abort", async () => {
    vi.useFakeTimers();
    class Request {
      static last: Request;
      upload = { onprogress: null as ((event: { lengthComputable: boolean; loaded: number; total: number }) => void) | null };
      onload: (() => void) | null = null;
      onerror: (() => void) | null = null;
      ontimeout: (() => void) | null = null;
      onabort: (() => void) | null = null;
      status = 200;
      responseText = JSON.stringify({ duplicate: false, file: intakeCollecting.files[0], intake: intakeCollecting });
      timeout = 0;
      withCredentials = true;
      headers: Record<string, string> = {};
      body: FormData | null = null;
      url = "";
      constructor() { Request.last = this; }
      open(_method: string, url: string) { this.url = url; }
      setRequestHeader(name: string, value: string) { this.headers[name] = value; }
      send(body: FormData) { this.body = body; }
      abort() { this.onabort?.(); }
    }
    vi.stubGlobal("XMLHttpRequest", Request);
    const progress = vi.fn();
    const api = collectorPanelApi("https://collector.example", "test-key");
    const request = api.upload(42, new File(["x"], "one.xlsx"), null, progress);
    const xhr = Request.last;
    expect(xhr.timeout).toBe(0);
    await vi.advanceTimersByTimeAsync(45_000);
    expect(xhr.url).toBe("https://collector.example/admin/api/collector/intakes/42/files");
    expect(xhr.withCredentials).toBe(false);
    expect(xhr.headers).toEqual({ Authorization: "Collector test-key" });
    expect(xhr.body?.get("file")).toBeInstanceOf(File);
    expect(xhr.body?.has("page_url")).toBe(false);
    xhr.upload.onprogress?.({ lengthComputable: true, loaded: 1, total: 2 });
    await vi.advanceTimersByTimeAsync(45_000);
    xhr.onload?.();
    await request;
    expect(progress.mock.calls.map(call => call[0])).toEqual([50, 100]);
    const abort = new AbortController();
    const cancelled = api.upload(42, new File(["x"], "two.xlsx"), "https://fund.example", progress, abort.signal);
    const rejected = expect(cancelled).rejects.toMatchObject({ status: 0 });
    abort.abort();
    await rejected;
    const stalled = api.upload(42, new File(["x"], "stalled.zip"), null, progress);
    const timedOut = expect(stalled).rejects.toMatchObject({ status: 0 });
    await vi.advanceTimersByTimeAsync(60_000);
    await timedOut;
    expect(vi.getTimerCount()).toBe(0);
  });
});
