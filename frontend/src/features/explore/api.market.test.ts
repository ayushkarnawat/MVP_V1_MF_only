import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import * as session from "../auth/session";
import { getCompare, getFundScenarios, getScreener, getStockFunds } from "./api";
import screener from "./fixtures/screener.json";
import compare from "./fixtures/compare.json";
import stockFunds from "./fixtures/stock_funds.json";
import scenarios from "./fixtures/scenarios.json";
import { DEFAULT_SCREENER_FILTERS, toScreenerQuery } from "./screenerFilters";

beforeEach(() => { vi.spyOn(session, "getToken").mockReturnValue("test-token"); });
afterEach(() => { invalidateApiCache(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("uses exact market URLs in contract order and forwards auth and cancellation on every call", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json({})); vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  await getScreener(undefined, signal);
  await getScreener({ scope: "member & one", size: 50, page: 2, dir: "asc", sort: "cost", history_min: 3, risk: "high", ret3y_min: "15", size_min: "1000", cost_max: "1.0", plan: "regular", amc: "a/b", category: "flexi_cap" }, signal);
  await getCompare([], undefined, signal);
  await getCompare(["a/b", "b"], { scope: "member & one" }, signal);
  await getStockFunds("INE0EX000001", undefined, signal);
  await getStockFunds("a/b", { scope: "member & one", size: 50, page: 2, plan: "regular" }, signal);
  await getFundScenarios("scheme", signal); await getFundScenarios("a/b", signal);
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname + new URL(url).search)).toEqual([
    "/explore/funds",
    "/explore/funds?category=flexi_cap&amc=a%2Fb&plan=regular&cost_max=1.0&size_min=1000&ret3y_min=15&risk=high&history_min=3&sort=cost&dir=asc&page=2&size=50&scope=member+%26+one",
    "/explore/compare?ids=", "/explore/compare?ids=a%2Fb%2Cb&scope=member+%26+one",
    "/explore/stocks/INE0EX000001/funds", "/explore/stocks/a%2Fb/funds?plan=regular&page=2&size=50&scope=member+%26+one",
    "/explore/funds/scheme/scenarios", "/explore/funds/a%2Fb/scenarios",
  ]);
  for (const [, options] of fetcher.mock.calls) {
    expect(options.headers.get("Authorization")).toBe("Bearer test-token"); expect(options.signal).toBe(signal);
  }
});
it("leaves validation to the server and preserves all compare ids", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json({})); vi.stubGlobal("fetch", fetcher);
  await getScreener({ plan: undefined, page: 0, size: 1, cost_max: "100" });
  await getStockFunds("isin", { plan: undefined, page: 0, size: 1 });
  await getCompare(["a", "b", "c"]); await getCompare([" a ", "a", "b", "c", "d"]);
  expect(new URL(fetcher.mock.calls[0][0]).search).toBe("?cost_max=100&page=0&size=1");
  expect(new URL(fetcher.mock.calls[1][0]).search).toBe("?page=0&size=1");
  expect(new URL(fetcher.mock.calls[2][0]).searchParams.get("ids")).toBe("a,b,c");
  expect(new URL(fetcher.mock.calls[3][0]).searchParams.get("ids")).toBe(" a ,a,b,c,d");
});
it("fetches compare twice with no-store", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json(compare)); vi.stubGlobal("fetch", fetcher);
  expect(await getCompare(["a", "b"])).toEqual(compare); await getCompare(["a", "b"]);
  expect(fetcher).toHaveBeenCalledTimes(2);
  for (const [, options] of fetcher.mock.calls) expect(options.cache).toBe("no-store");
});
it.each([
  ["screener", () => getScreener(), screener],
  ["stock funds", () => getStockFunds("isin"), stockFunds],
  ["scenarios", () => getFundScenarios("scheme"), scenarios],
] as const)("caches repeated %s reads", async (_name, load, payload) => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json(payload)); vi.stubGlobal("fetch", fetcher);
  expect(await load()).toEqual(payload); expect(await load()).toEqual(payload);
  expect(fetcher).toHaveBeenCalledTimes(1); expect(fetcher.mock.calls[0][1].cache).not.toBe("no-store");
});
it.each([404, 422])("raises ApiError with status %s", async status => {
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => Response.json({ detail: "Unavailable." }, { status })));
  const error = await getCompare(["missing"]).catch((reason: unknown) => reason);
  expect(error).toBeInstanceOf(ApiError); expect(error).toMatchObject({ status });
});
it("preserves the structured compare too_many error payload", async () => {
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => Response.json({ detail: { code: "too_many", max: 3, message: "Compare takes up to 3 funds." } }, { status: 422 })));
  const error = await getCompare(["a", "b", "c", "d"]).catch((reason: unknown) => reason);
  expect(error).toBeInstanceOf(ApiError); expect(error).toMatchObject({ status: 422, payload: { code: "too_many", max: 3 } });
});
it("serialises the filter query in API contract order", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json(screener)); vi.stubGlobal("fetch", fetcher);
  await getScreener(toScreenerQuery({ ...DEFAULT_SCREENER_FILTERS, category: "flexi_cap", amc: "a/b", costMax: "1.0", sizeMin: "1000", ret3yMin: "15", risk: "low", historyMin: 3 }, { sort: "ret_3y", dir: "desc", page: 2, size: 25, scope: "family" }));
  expect(new URL(fetcher.mock.calls[0][0]).search).toBe("?category=flexi_cap&amc=a%2Fb&plan=direct&cost_max=1.0&size_min=1000&ret3y_min=15&risk=low&history_min=3&sort=ret_3y&dir=desc&page=2&size=25&scope=family");
});
