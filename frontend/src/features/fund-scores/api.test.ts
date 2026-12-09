import { afterEach, expect, it, vi } from "vitest";
import { ApiError, invalidateApiCache } from "@/lib/apiClient";
import * as session from "../auth/session";
import ready from "./fixtures/fund_scores.json";
import hidden from "./fixtures/fund_scores_hidden.json";
import { fetchFundScores } from "./api";

afterEach(() => { invalidateApiCache(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
it("requests the combined or encoded member scope with authentication", async () => {
  vi.spyOn(session, "getToken").mockReturnValue("synthetic-token");
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async () => Response.json(ready));
  vi.stubGlobal("fetch", fetcher);
  expect(await fetchFundScores("combined")).toEqual(ready);
  expect(await fetchFundScores("member & one")).toEqual(ready);
  expect(fetcher.mock.calls.map(([url]) => new URL(String(url)).search)).toEqual(["?scope=combined", "?scope=member+%26+one"]);
  for (const [url, options] of fetcher.mock.calls) {
    expect(new URL(String(url)).pathname).toBe("/analytics/fund-scores");
    expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer synthetic-token");
    expect(options?.cache).toBe("no-store");
  }
});
it("preserves the hidden response and structured HTTP errors", async () => {
  vi.stubGlobal("fetch", vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json(hidden))
    .mockResolvedValueOnce(Response.json({ detail: { code: "denied" } }, { status: 403 })));
  expect(await fetchFundScores("combined")).toEqual(hidden);
  await expect(fetchFundScores("member")).rejects.toMatchObject({ status: 403, payload: { code: "denied" } } satisfies Partial<ApiError>);
});
