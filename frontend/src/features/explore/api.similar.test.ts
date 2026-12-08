import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import * as session from "../auth/session";
import { getSimilarFunds } from "./api";
import golden from "./fixtures/similar.json";

beforeEach(() => { vi.spyOn(session, "getToken").mockReturnValue("test-token"); });
afterEach(() => { invalidateApiCache(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it("uses the exact similar URL without a query and forwards auth and cancellation", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json(golden)); vi.stubGlobal("fetch", fetcher);
  const signal = new AbortController().signal;
  await getSimilarFunds(golden.scheme_id, signal);
  await getSimilarFunds("a/b", signal);
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname + new URL(url).search)).toEqual([
    `/explore/funds/${golden.scheme_id}/similar`, "/explore/funds/a%2Fb/similar",
  ]);
  for (const [, options] of fetcher.mock.calls) {
    expect(options.headers.get("Authorization")).toBe("Bearer test-token");
    expect(options.signal).toBe(signal);
  }
});
it("caches repeated reads and returns the fixture unchanged", async () => {
  const fetcher = vi.fn().mockImplementation(async () => Response.json(golden)); vi.stubGlobal("fetch", fetcher);
  expect(await getSimilarFunds(golden.scheme_id)).toEqual(golden);
  expect(await getSimilarFunds(golden.scheme_id)).toEqual(golden);
  expect(fetcher).toHaveBeenCalledTimes(1);
  expect(fetcher.mock.calls[0][1].cache).not.toBe("no-store");
});
it("raises ApiError with status 404", async () => {
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => Response.json({ detail: { code: "scheme_not_found" } }, { status: 404 })));
  const error = await getSimilarFunds("missing").catch((reason: unknown) => reason);
  expect(error).toBeInstanceOf(ApiError); expect(error).toMatchObject({ status: 404 });
});
