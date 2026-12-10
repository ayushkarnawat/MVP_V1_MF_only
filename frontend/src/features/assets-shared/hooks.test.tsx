import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import { useAssetConsent, useAssetResource, useAssetScope, useDataSources } from "./hooks";
import consent from "./consent_state.json";
import sources from "./data_sources.json";

vi.mock("../individual-fund/useFundSection", () => ({ useFundPageScope: () => "combined" }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

it("hooks return loading, ready, empty, error, unavailable states", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json({ rows: ["one"] }));
  const options = { isEmpty: (body: { rows: string[] }) => body.rows.length === 0 };
  const { result } = renderHook(() => useAssetResource<{ rows: string[] }>("/synthetic", options));
  expect(result.current.status).toBe("loading");
  await waitFor(() => expect(result.current.status).toBe("ready"));
  fetcher.mockResolvedValueOnce(Response.json({ rows: [] }));
  act(() => result.current.retry());
  expect(result.current.data).toBeNull();
  await waitFor(() => expect(result.current.status).toBe("empty"));
  const partial = { status: "unavailable", rows: ["one"] };
  fetcher.mockResolvedValueOnce(Response.json(partial));
  act(() => result.current.retry());
  await waitFor(() => expect(result.current.status).toBe("unavailable"));
  expect(result.current.data).toEqual(partial);
  for (const status of [403, 404, 422]) {
    fetcher.mockResolvedValueOnce(Response.json({ detail: { code: "asset_consent_required" } }, { status }));
    act(() => result.current.retry());
    await waitFor(() => expect(result.current.status).toBe("error"));
    expect(result.current.error).toBeInstanceOf(client.ApiError);
    expect(result.current.error).toMatchObject({ status, payload: { code: "asset_consent_required" } });
  }
  expect(fetcher.mock.calls.at(-1)?.[1]?.cache).toBe("no-store");
});

it("disables null paths, clears old data on path change and ignores late responses", async () => {
  let resolveOld!: (response: Response) => void;
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementationOnce(() => new Promise(resolve => { resolveOld = resolve; }))
    .mockResolvedValueOnce(Response.json({ value: "new" }));
  const { result, rerender, unmount } = renderHook(({ path }) => useAssetResource<{ value: string }>(path), { initialProps: { path: null as string | null } });
  expect(fetcher).not.toHaveBeenCalled();
  expect(result.current).toMatchObject({ status: "empty", data: null, error: null });
  rerender({ path: "/old" });
  const oldSignal = fetcher.mock.calls[0][1]?.signal;
  rerender({ path: "/new" });
  expect(oldSignal?.aborted).toBe(true);
  expect(result.current.data).toBeNull();
  await waitFor(() => expect(result.current.data).toEqual({ value: "new" }));
  await act(async () => { resolveOld(Response.json({ value: "old" })); });
  expect(result.current.data).toEqual({ value: "new" });
  unmount();
  expect(fetcher.mock.calls[1][1]?.signal?.aborted).toBe(true);
});

it("wraps consent, sources, scope and custom unavailable detection", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async url => Response.json(url.endsWith("consent") ? consent : sources));
  const { result } = renderHook(() => ({ consent: useAssetConsent(), sources: useDataSources(), scope: useAssetScope() }));
  await waitFor(() => expect(result.current.sources.status).toBe("ready"));
  expect(result.current.consent.data).toEqual(consent);
  expect(result.current.scope).toBe("combined");
  expect(fetcher.mock.calls.find(([url]) => url.endsWith("consent"))?.[1]?.cache).toBe("no-store");
  fetcher.mockResolvedValueOnce(Response.json({ available: false }));
  const custom = renderHook(() => useAssetResource<{ available: boolean }>("/custom", { isUnavailable: data => !data.available }));
  await waitFor(() => expect(custom.result.current.status).toBe("unavailable"));
  expect(custom.result.current.data).toEqual({ available: false });
});
