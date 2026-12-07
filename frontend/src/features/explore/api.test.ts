import { afterEach, expect, it, vi } from "vitest";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import * as session from "../auth/session";
import { getCalcSeries, getExploreHome, getHomePortfolio, getFitConsent, getFundOverview, getPortfolioFit, postFitConsent, searchFunds } from "./api";
import home from "./fixtures/home.json";
import portfolio from "./fixtures/home_portfolio.json";

it("gets scoped home portfolio with authentication and cancellation", async () => {
  vi.spyOn(session, "getToken").mockReturnValue("test-token");
  const fetcher = vi.fn().mockResolvedValue(Response.json(portfolio.ready));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  expect(await getHomePortfolio("member & one", signal)).toEqual(portfolio.ready);
  const [url, options] = fetcher.mock.calls[0];
  expect(new URL(url).pathname + new URL(url).search).toBe("/explore/home/portfolio?scope=member+%26+one");
  expect(options.headers.get("Authorization")).toBe("Bearer test-token");
  expect(options.signal).toBe(signal);
});

afterEach(() => { invalidateApiCache(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("gets home facts from the authenticated route and forwards cancellation", async () => {
  vi.spyOn(session, "getToken").mockReturnValue("test-token");
  const fetcher = vi.fn().mockResolvedValue(Response.json(home));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  expect(await getExploreHome(signal)).toEqual(home);
  expect(fetcher).toHaveBeenCalledTimes(1);
  const [url, options] = fetcher.mock.calls[0];
  expect(new URL(url).pathname + new URL(url).search).toBe("/explore/home");
  expect(options.headers.get("Authorization")).toBe("Bearer test-token");
  expect(options.signal).toBe(signal);
});

it("uses the six mounted routes, authentication, encoded parameters and search cancellation", async () => {
  vi.spyOn(session, "getToken").mockReturnValue("test-token");
  const fetcher = vi.fn().mockImplementation(async () => Response.json({ nav: "12.3456" }));
  vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  expect(await searchFunds("dir & growth", signal)).toEqual({ nav: "12.3456" });
  await getPortfolioFit("a/b", "member & one");
  await getFundOverview("a/b");
  await getCalcSeries("a/b");
  await getFitConsent();
  fetcher.mockResolvedValueOnce(new Response(null, { status: 204 }));
  expect(await postFitConsent()).toBeUndefined();
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname + new URL(url).search)).toEqual([
    "/explore/search?q=dir+%26+growth", "/explore/funds/a%2Fb/portfolio-fit?scope=member+%26+one",
    "/explore/funds/a%2Fb/overview", "/explore/funds/a%2Fb/calc-series",
    "/explore/portfolio-fit/consent", "/explore/portfolio-fit/consent",
  ]);
  for (const [, options] of fetcher.mock.calls) expect(options.headers.get("Authorization")).toBe("Bearer test-token");
  expect(fetcher.mock.calls[0][1].signal).toBe(signal);
  expect(fetcher.mock.calls[4][1].cache).toBe("no-store");
  expect(fetcher.mock.calls[5][1]).toMatchObject({ method: "POST", body: JSON.stringify({ action: "give" }) });
});

it("preserves unavailable results and structured errors, and propagates cancellation", async () => {
  const unavailable = { status: "unavailable", reason: "consent_required" };
  const fetcher = vi.fn().mockResolvedValueOnce(Response.json(unavailable))
    .mockResolvedValueOnce(Response.json({ detail: { code: "consent_required" } }, { status: 403 }))
    .mockRejectedValueOnce(new DOMException("Aborted", "AbortError"));
  vi.stubGlobal("fetch", fetcher);
  expect(await getPortfolioFit("id", "family")).toEqual(unavailable);
  await expect(getFitConsent()).rejects.toMatchObject({ status: 403, payload: { code: "consent_required" } } satisfies Partial<ApiError>);
  await expect(searchFunds("query", new AbortController().signal)).rejects.toMatchObject({ name: "AbortError" });
});

it("posts withdrawal and refreshes consent without reusing an accepted response", async () => {
  const fetcher = vi.fn().mockResolvedValueOnce(Response.json({ accepted: true }))
    .mockResolvedValueOnce(new Response(null, { status: 204 }))
    .mockResolvedValueOnce(Response.json({ accepted: false }));
  vi.stubGlobal("fetch", fetcher);
  expect(await getFitConsent()).toEqual({ accepted: true });
  await postFitConsent("withdraw");
  expect(await getFitConsent()).toEqual({ accepted: false });
  expect(fetcher.mock.calls[1][1].headers.get("Content-Type")).toBe("application/json");
  expect(fetcher.mock.calls[1][1].body).toBe(JSON.stringify({ action: "withdraw" }));
});
