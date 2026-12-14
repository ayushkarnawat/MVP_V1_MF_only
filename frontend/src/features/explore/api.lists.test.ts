import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import * as session from "../auth/session";
import { deleteWatchlist, getAmcFunds, getAmcs, getCategories, getCategoryFunds, getWatchlist, putWatchlist } from "./api";
import categories from "./fixtures/categories.json";

beforeEach(() => { vi.spyOn(session, "getToken").mockReturnValue("test-token"); });
afterEach(() => { invalidateApiCache(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("uses exact list URLs with defined query values in contract order and forwards cancellation", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json(categories));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  const query = { scope: "member & one", size: 50, page: 2, dir: "asc", sort: "cost", plan: "regular" } as const;
  expect(await getCategories(undefined, signal)).toEqual(categories);
  await getCategories({ scope: "member & one", measure: "risk_adjusted", plan: "regular" }, signal);
  await getCategoryFunds("flexi_cap", undefined, signal);
  await getCategoryFunds("a/b", { ...query, group: "index & etfs" }, signal);
  await getAmcs(undefined, signal);
  await getAmcs({ plan: "regular" }, signal);
  await getAmcFunds("example_mutual_fund", undefined, signal);
  await getAmcFunds("a/b", query, signal);
  await getWatchlist(signal);
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname + new URL(url).search)).toEqual([
    "/explore/categories", "/explore/categories?plan=regular&measure=risk_adjusted&scope=member+%26+one",
    "/explore/categories/flexi_cap/funds", "/explore/categories/a%2Fb/funds?group=index+%26+etfs&plan=regular&sort=cost&dir=asc&page=2&size=50&scope=member+%26+one",
    "/explore/amcs", "/explore/amcs?plan=regular",
    "/explore/amcs/example_mutual_fund/funds", "/explore/amcs/a%2Fb/funds?plan=regular&sort=cost&dir=asc&page=2&size=50&scope=member+%26+one",
    "/explore/watchlist",
  ]);
  for (const [, options] of fetcher.mock.calls) {
    expect(options.headers.get("Authorization")).toBe("Bearer test-token");
    expect(options.signal).toBe(signal);
  }
  expect(fetcher.mock.calls[8][1].cache).toBe("no-store");
});

it("omits undefined options without adding defaults or validating server ranges", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json({}));
  vi.stubGlobal("fetch", fetcher);
  await getCategories({});
  await getAmcs({});
  await getCategoryFunds("a/b", { plan: undefined, page: 0, size: 1 });
  await getCategoryFunds("a/b", { q: "blue chip", scope: "family" });
  await getAmcFunds("a/b", {});
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname + new URL(url).search)).toEqual([
    "/explore/categories", "/explore/amcs", "/explore/categories/a%2Fb/funds?page=0&size=1",
    "/explore/categories/a%2Fb/funds?scope=family&q=blue+chip", "/explore/amcs/a%2Fb/funds",
  ]);
});

it("always fetches the current watchlist", async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(Response.json({ rows: [] }))
    .mockResolvedValueOnce(Response.json({ rows: [{ name: "Cedar" }] }));
  vi.stubGlobal("fetch", fetcher);
  expect(await getWatchlist()).toEqual({ rows: [] });
  expect(await getWatchlist()).toEqual({ rows: [{ name: "Cedar" }] });
  expect(fetcher).toHaveBeenCalledTimes(2);
});

it.each([undefined, true, false])("puts alerts %s using only the allowed body and an encoded id", async alerts => {
  const item = { scheme_id: "a/b", added_at: "2026-12-07T12:00:00Z", alerts: true };
  const fetcher = vi.fn().mockResolvedValue(Response.json(item));
  vi.stubGlobal("fetch", fetcher);
  expect(await putWatchlist("a/b", alerts)).toEqual(item);
  const [url, options] = fetcher.mock.calls[0];
  expect(new URL(url).pathname).toBe("/explore/watchlist/a%2Fb");
  expect(options).toMatchObject({ method: "PUT", body: JSON.stringify(alerts === undefined ? {} : { alerts }) });
  expect(options.headers.get("Content-Type")).toBe("application/json");
  expect(options.headers.get("Authorization")).toBe("Bearer test-token");
});

it("deletes an encoded id and resolves undefined on 204 without a body", async () => {
  const fetcher = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetcher);
  expect(await deleteWatchlist("a/b")).toBeUndefined();
  const [url, options] = fetcher.mock.calls[0];
  expect(new URL(url).pathname).toBe("/explore/watchlist/a%2Fb");
  expect(options.method).toBe("DELETE");
  expect(options.body).toBeUndefined();
  expect(options.headers.get("Authorization")).toBe("Bearer test-token");
});

it.each(["put", "delete"])("invalidates cached lists after a watchlist %s", async method => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json(categories));
  vi.stubGlobal("fetch", fetcher);
  await getCategories();
  await getCategories();
  expect(fetcher).toHaveBeenCalledTimes(1);
  if (method === "put") await putWatchlist("id");
  else {
    fetcher.mockResolvedValueOnce(new Response(null, { status: 204 }));
    await deleteWatchlist("id");
  }
  await getCategories();
  expect(fetcher).toHaveBeenCalledTimes(3);
});

it.each([404, 422])("raises ApiError with status %s", async status => {
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => Response.json({ detail: "List unavailable." }, { status })));
  const error = await getCategoryFunds("missing").catch((reason: unknown) => reason);
  expect(error).toBeInstanceOf(ApiError);
  expect(error).toMatchObject({ status });
});
it("sends scope on the watchlist read only for a member", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json({ rows: [] }));
  vi.stubGlobal("fetch", fetcher);
  await getWatchlist(undefined, "m-1");
  await getWatchlist(undefined, "family");
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname + new URL(url).search)).toEqual(["/explore/watchlist?scope=m-1", "/explore/watchlist"]);
});
