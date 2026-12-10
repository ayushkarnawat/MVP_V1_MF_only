import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import * as hooks from "./hooks";
import dashboard from "./fixtures/gold_dashboard_family.json";
import empty from "./fixtures/gold_empty.json";
import series from "./fixtures/sgb_series_search.json";

const scope = vi.hoisted(() => ({ value: "combined" }));
vi.mock("../individual-fund/useFundSection", () => ({ useFundPageScope: () => scope.value }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.useRealTimers(); scope.value = "combined"; });

it("hooks return loading, ready, empty, error, unavailable states", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockResolvedValueOnce(Response.json(dashboard));
  const { result, rerender } = renderHook(() => hooks.useGoldDashboard());
  expect(result.current.status).toBe("loading");
  await waitFor(() => expect(result.current.status).toBe("ready"));
  scope.value = "00000000-0000-0000-0000-000000000065";
  fetcher.mockResolvedValueOnce(Response.json(empty));
  rerender();
  expect(result.current.data).toBeNull();
  await waitFor(() => expect(result.current.status).toBe("empty"));
  expect(fetcher.mock.calls.at(-1)?.[0]).toMatch(/scope=00000000-0000-0000-0000-000000000065$/);
  const partial = { ...dashboard, status: "unavailable", price: null };
  fetcher.mockResolvedValueOnce(Response.json(partial));
  act(() => result.current.retry());
  await waitFor(() => expect(result.current.status).toBe("unavailable"));
  expect(result.current.data).toEqual(partial);
  fetcher.mockResolvedValueOnce(Response.json({ detail: "No consent" }, { status: 403 }));
  act(() => result.current.retry());
  await waitFor(() => expect(result.current.status).toBe("error"));
  expect(result.current.error).toBeInstanceOf(client.ApiError);
});

it("wraps holding, past, reminders, series and rates routes", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async url => Response.json(
    url.includes("/past?") ? { holdings: [] } : url.includes("/reminders") ? { reminders: [] } : url.includes("sgb-series") ? series : url.includes("metals/rates") ? { rates: [] } : { holding: dashboard.holdings[0] },
  ));
  const { result } = renderHook(() => ({ holding: hooks.useGoldHolding("a/b"), past: hooks.useGoldPast(), reminders: hooks.useGoldReminders("a/b"), series: hooks.useSgbSeriesSearch("Series III"), rates: hooks.useGoldRates("2026-01-01", "2026-02-01") }));
  await waitFor(() => expect(result.current.series.status).toBe("ready"));
  await waitFor(() => expect(result.current.holding.status).toBe("ready"));
  expect(result.current.past.status).toBe("empty");
  expect(result.current.reminders.status).toBe("empty");
  expect(result.current.rates.status).toBe("empty");
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname)).toEqual(expect.arrayContaining(["/gold/holdings/a%2Fb", "/gold/past", "/gold/holdings/a%2Fb/reminders", "/gold/sgb-series", "/metals/rates"]));
});

it("debounces changed SGB queries and cancels earlier requests", async () => {
  vi.useFakeTimers();
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json(series));
  const { rerender } = renderHook(({ q }) => hooks.useSgbSeriesSearch(q), { initialProps: { q: "2020" } });
  await act(async () => {});
  rerender({ q: "2023" });
  await act(async () => { vi.advanceTimersByTime(299); });
  expect(fetcher).toHaveBeenCalledTimes(1);
  await act(async () => { vi.advanceTimersByTime(1); });
  expect(fetcher).toHaveBeenCalledTimes(2);
  expect(fetcher.mock.calls[1][0]).toMatch(/q=2023$/);
  expect(fetcher.mock.calls[0][1]?.signal?.aborted).toBe(true);
});
