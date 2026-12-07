import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, cachedFetch } from "@/lib/apiClient";
import { useExploreSection } from "./useExploreSection";

vi.mock("@/lib/apiClient", async (importOriginal) => ({
  ...await importOriginal<typeof import("@/lib/apiClient")>(),
  cachedFetch: vi.fn(),
}));
vi.mock("@/features/auth/session", () => ({ getToken: () => "synthetic-token" }));

const fetchMock = vi.mocked(cachedFetch);
const body = (value: unknown) => new Response(JSON.stringify(value), { status: 200 });

beforeEach(() => fetchMock.mockReset());
afterEach(() => vi.restoreAllMocks());

describe("useExploreSection", () => {
  it("fetches the path with authentication and preserves unavailable reasons", async () => {
    fetchMock.mockResolvedValue(body({ status: "unavailable", reason: "no_portfolio" }));
    const { result } = renderHook(() => useExploreSection<{ value: string }>("/explore/funds/example/portfolio-fit"));
    expect(result.current.status).toBe("loading");
    await waitFor(() => expect(result.current.status).toBe("unavailable"));
    expect(result.current.reason).toBe("no_portfolio");
    expect(result.current.data).toBeNull();
    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toMatch(/\/explore\/funds\/example\/portfolio-fit$/);
    expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer synthetic-token");
    expect(options?.signal).toBeInstanceOf(AbortSignal);
  });
  it("retains HTTP errors and retries the failed section", async () => {
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({ detail: "unavailable" }), { status: 503 }))
      .mockResolvedValueOnce(body({ value: "12.30" }));
    const { result } = renderHook(() => useExploreSection<{ value: string }>("/explore/example"));
    await waitFor(() => expect(result.current.status).toBe("error"));
    expect(result.current.error).toBeInstanceOf(ApiError);
    expect(result.current.error).toMatchObject({ status: 503, payload: "unavailable" });
    act(() => result.current.retry());
    await waitFor(() => expect(result.current.data).toEqual({ value: "12.30" }));
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
  it("aborts on path change and unmount and ignores a late previous answer", async () => {
    let resolveFirst!: (response: Response) => void;
    fetchMock.mockImplementationOnce(() => new Promise<Response>(resolve => { resolveFirst = resolve; }))
      .mockResolvedValueOnce(body({ value: "second" }));
    const { result, rerender, unmount } = renderHook(({ path }) => useExploreSection<{ value: string }>(path), {
      initialProps: { path: "/explore/first" },
    });
    const firstSignal = fetchMock.mock.calls[0][1]?.signal;
    rerender({ path: "/explore/second" });
    expect(firstSignal?.aborted).toBe(true);
    await waitFor(() => expect(result.current.data).toEqual({ value: "second" }));
    await act(async () => { resolveFirst(body({ value: "late" })); });
    expect(result.current.data).toEqual({ value: "second" });
    rerender({ path: "/explore/second" });
    expect(fetchMock).toHaveBeenCalledTimes(2);
    unmount();
    expect(fetchMock.mock.calls[1][1]?.signal?.aborted).toBe(true);
  });
});
