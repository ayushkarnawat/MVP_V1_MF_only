import { afterEach, describe, expect, it, vi } from "vitest";
import { cachedFetch, invalidateApiCache } from "./apiClient";

function jsonResponse(body: unknown) {
  return new Response(JSON.stringify(body), { status: 200 });
}

describe("cachedFetch", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    invalidateApiCache();
  });

  it("clears the cached reads after any successful write sent through it", async () => {
    const mockFetch = vi.fn().mockImplementation(async () => jsonResponse({ value: 1 }));
    vi.stubGlobal("fetch", mockFetch);
    await cachedFetch("http://api/x", { method: "GET" });
    await cachedFetch("http://api/x", { method: "GET" });
    expect(mockFetch).toHaveBeenCalledTimes(1);
    await cachedFetch("http://api/y", { method: "POST" });
    await cachedFetch("http://api/x", { method: "GET" });
    expect(mockFetch).toHaveBeenCalledTimes(3); // the POST, then a fresh GET
  });

  it("also clears the cached reads after a write that opts out of the cache (a Retry POST)", async () => {
    const mockFetch = vi.fn().mockImplementation(async () => jsonResponse({ value: 1 }));
    vi.stubGlobal("fetch", mockFetch);
    await cachedFetch("http://api/x", { method: "GET" });
    await cachedFetch("http://api/y", { method: "POST", cache: "no-store" });
    await cachedFetch("http://api/x", { method: "GET" });
    expect(mockFetch).toHaveBeenCalledTimes(3);
  });

  it("dedupes a repeated GET to the same url within the TTL window", async () => {
    const mockFetch = vi.fn().mockResolvedValue(jsonResponse({ value: 1 }));
    vi.stubGlobal("fetch", mockFetch);

    const first = await cachedFetch("http://api/x", { method: "GET" });
    const second = await cachedFetch("http://api/x", { method: "GET" });

    expect(mockFetch).toHaveBeenCalledTimes(1);
    await expect(first.json()).resolves.toEqual({ value: 1 });
    await expect(second.json()).resolves.toEqual({ value: 1 });
  });

  it("re-fetches once the TTL window has elapsed", async () => {
    const mockFetch = vi.fn().mockImplementation(() =>
      Promise.resolve(jsonResponse({ value: 1 })),
    );
    vi.stubGlobal("fetch", mockFetch);
    const nowSpy = vi.spyOn(Date, "now").mockReturnValue(1_000_000);

    await cachedFetch("http://api/x", { method: "GET" });
    nowSpy.mockReturnValue(1_000_000 + 61_000);
    await cachedFetch("http://api/x", { method: "GET" });

    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it("does not cache non-GET requests", async () => {
    const mockFetch = vi.fn().mockResolvedValue(jsonResponse({ value: 1 }));
    vi.stubGlobal("fetch", mockFetch);

    await cachedFetch("http://api/x", { method: "POST" });
    await cachedFetch("http://api/x", { method: "POST" });

    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it("does not cache a failed response", async () => {
    const mockFetch = vi.fn().mockResolvedValue(new Response("error", { status: 500 }));
    vi.stubGlobal("fetch", mockFetch);

    await cachedFetch("http://api/x", { method: "GET" });
    await cachedFetch("http://api/x", { method: "GET" });

    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it("invalidateApiCache forces the next GET to hit the network again", async () => {
    const mockFetch = vi.fn().mockImplementation(() =>
      Promise.resolve(jsonResponse({ value: 1 })),
    );
    vi.stubGlobal("fetch", mockFetch);

    await cachedFetch("http://api/x", { method: "GET" });
    invalidateApiCache();
    await cachedFetch("http://api/x", { method: "GET" });

    expect(mockFetch).toHaveBeenCalledTimes(2);
  });

  it("does not retain a response whose body is aborted after headers arrive", async () => {
    const controller = new AbortController();
    const abortableBody = new ReadableStream({
      start(streamController) {
        controller.signal.addEventListener("abort", () => {
          streamController.error(
            controller.signal.reason ?? new DOMException("Aborted", "AbortError"),
          );
        });
      },
    });
    const mockFetch = vi
      .fn()
      .mockResolvedValueOnce(new Response(abortableBody, { status: 200 }))
      .mockResolvedValueOnce(jsonResponse({ value: 2 }));
    vi.stubGlobal("fetch", mockFetch);

    const interruptedRequest = cachedFetch("http://api/x", {
      method: "GET",
      signal: controller.signal,
    });
    await vi.waitFor(() => expect(mockFetch).toHaveBeenCalledTimes(1));
    controller.abort();

    await expect(interruptedRequest).rejects.toMatchObject({ name: "AbortError" });

    const retry = await cachedFetch("http://api/x", { method: "GET" });
    await expect(retry.json()).resolves.toEqual({ value: 2 });
    expect(mockFetch).toHaveBeenCalledTimes(2);
  });
});
