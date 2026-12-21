import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import * as session from "../auth/session";
import * as api from "./api";
import type { RollingWindow } from "./types";
import expenses from "./fixtures/expenses.json";
import details from "./fixtures/scheme_details.json";
import months from "./fixtures/holdings_months.json";
import changes from "./fixtures/holdings_changes.json";
import rolling from "./fixtures/rolling_stats.json";
import risk from "./fixtures/risk.json";
import aum from "./fixtures/aum_flows.json";
import manager from "./fixtures/manager.json";
import sectors from "./fixtures/sector_history.json";
import updates from "./fixtures/updates.json";
import score from "./fixtures/score.json";

beforeEach(() => { invalidateApiCache(); vi.spyOn(session, "getToken").mockReturnValue("test-token"); });
afterEach(() => { invalidateApiCache(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
const cases = [
  { path: "expense-history", body: expenses, call: (id: string, signal?: AbortSignal) => api.getExpenseHistory(id, signal) },
  { path: "scheme-details", body: details, call: (id: string, signal?: AbortSignal) => api.getSchemeDetails(id, signal) },
  { path: "months", body: months, call: (id: string, signal?: AbortSignal) => api.getHoldingsMonths(id, signal) },
  { path: "holdings-changes", body: changes, call: (id: string, signal?: AbortSignal) => api.getHoldingsChanges(id, undefined, signal) },
  { path: "rolling-stats", body: rolling, call: (id: string, signal?: AbortSignal) => api.getRollingStats(id, undefined, signal) },
  { path: "risk", body: risk, call: (id: string, signal?: AbortSignal) => api.getFundRisk(id, signal) },
  { path: "aum-flows", body: aum, call: (id: string, signal?: AbortSignal) => api.getAumFlows(id, signal) },
  { path: "manager", body: manager, call: (id: string, signal?: AbortSignal) => api.getFundManager(id, signal) },
];
for (const { path, body, call } of cases) {
  it(`${path} encodes the id, forwards auth and cancellation, and returns the unchanged golden`, async () => {
    const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(body));
    vi.stubGlobal("fetch", fetcher);
    const signal = new AbortController().signal;
    expect(await call("a/b", signal)).toEqual(body);
    const [url, options] = fetcher.mock.calls[0];
    const parsed = new URL(String(url));
    expect(parsed.pathname + parsed.search).toBe(`/explore/funds/a%2Fb/${path}`);
    expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer test-token");
    expect(options?.signal).toBe(signal);
    expect(options?.cache).not.toBe("no-store");
  });
  it(`${path} uses the reference-data cache`, async () => {
    const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(body));
    vi.stubGlobal("fetch", fetcher);
    expect(await call("id")).toEqual(body);
    expect(await call("id")).toEqual(body);
    expect(fetcher).toHaveBeenCalledTimes(1);
  });
  it(`${path} raises ApiError on 404`, async () => {
    vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => Response.json({ detail: "Missing." }, { status: 404 })));
    const error = await call("missing").catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404 });
  });
}
it("adds only a defined month or rolling window query", async () => {
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json({}));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  await api.getHoldingsChanges("a/b", "2026-07-01", signal);
  await api.getRollingStats("a/b", 60, signal);
  expect(fetcher.mock.calls.map(([url]) => { const parsed = new URL(String(url)); return parsed.pathname + parsed.search; })).toEqual([
    "/explore/funds/a%2Fb/holdings-changes?month=2026-07-01", "/explore/funds/a%2Fb/rolling-stats?window=60",
  ]);
  for (const [, options] of fetcher.mock.calls) {
    expect(options?.signal).toBe(signal);
    expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer test-token");
  }
});
it("leaves validation to the server and raises ApiError for a hand-built window=7 call", async () => {
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json({ detail: "Invalid window." }, { status: 422 }));
  vi.stubGlobal("fetch", fetcher);
  const error = await api.getRollingStats("a/b", 7 as RollingWindow).catch((reason: unknown) => reason);
  expect(error).toBeInstanceOf(ApiError);
  expect(error).toMatchObject({ status: 422 });
  expect(new URL(String(fetcher.mock.calls[0][0])).search).toBe("?window=7");
});
it("sector history sends the months query, auth and cancellation and returns the unchanged golden", async () => {
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(sectors));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  expect(await api.getFundSectors("a/b", 24, signal)).toEqual(sectors);
  const [url, options] = fetcher.mock.calls[0];
  const parsed = new URL(String(url));
  expect(parsed.pathname + parsed.search).toBe("/explore/funds/a%2Fb/sectors?months=24");
  expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer test-token");
  expect(options?.signal).toBe(signal);
  expect(options?.cache).not.toBe("no-store");
});
it("updates adds only a defined kind and returns the unchanged golden", async () => {
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(updates));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  expect(await api.getFundUpdates("a/b", undefined, signal)).toEqual(updates);
  expect(await api.getFundUpdates("a/b", "manager_change", signal)).toEqual(updates);
  expect(fetcher.mock.calls.map(([url]) => { const parsed = new URL(String(url)); return parsed.pathname + parsed.search; })).toEqual([
    "/explore/funds/a%2Fb/updates", "/explore/funds/a%2Fb/updates?kind=manager_change",
  ]);
  for (const [, options] of fetcher.mock.calls) {
    expect(options?.signal).toBe(signal);
    expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer test-token");
  }
});
it("sector history and updates use the reference-data cache and raise ApiError on 404", async () => {
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(sectors));
  vi.stubGlobal("fetch", fetcher);
  await api.getFundSectors("id", 12);
  await api.getFundSectors("id", 12);
  expect(fetcher).toHaveBeenCalledTimes(1);
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => Response.json({ detail: "Missing." }, { status: 404 })));
  for (const call of [() => api.getFundSectors("missing", 12), () => api.getFundUpdates("missing")]) {
    const error = await call().catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404 });
  }
});
it("score sends auth and cancellation to the encoded fund path and returns the unchanged golden", async () => {
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(score));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  expect(await api.getFundScore("a/b", signal)).toEqual(score);
  const [url, options] = fetcher.mock.calls[0];
  const parsed = new URL(String(url));
  expect(parsed.pathname + parsed.search).toBe("/explore/funds/a%2Fb/score");
  expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer test-token");
  expect(options?.signal).toBe(signal);
});
it("methodology calls the score methodology path with auth and cancellation", async () => {
  const methodology = { status: "ready", methodology_version: "2.0", sections: [{ key: "k", title: "T", paragraphs: ["P."] }] };
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(methodology));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  expect(await api.getScoreMethodology(signal)).toEqual(methodology);
  const [url, options] = fetcher.mock.calls[0];
  const parsed = new URL(String(url));
  expect(parsed.pathname + parsed.search).toBe("/explore/score/methodology");
  expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer test-token");
  expect(options?.signal).toBe(signal);
});
it("score and methodology raise ApiError on 404", async () => {
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => Response.json({ detail: "Missing." }, { status: 404 })));
  for (const call of [() => api.getFundScore("missing"), () => api.getScoreMethodology()]) {
    const error = await call().catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404 });
  }
});
