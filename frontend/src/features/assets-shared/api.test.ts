import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import * as session from "../auth/session";
import { deleteAssetConsent, getAssetConsent, getDataSources, postAssetConsent } from "./api";
import consent from "./consent_state.json";
import sources from "./data_sources.json";

afterEach(() => { client.invalidateApiCache(); vi.restoreAllMocks(); });

it("api uses cachedFetch GET with member id or aggregate route", async () => {
  vi.spyOn(session, "getToken").mockReturnValue("synthetic-token");
  const fetcher = vi.spyOn(client, "cachedFetch").mockResolvedValueOnce(Response.json(consent))
    .mockResolvedValueOnce(Response.json(sources));
  expect(await getAssetConsent()).toEqual(consent);
  expect(await getDataSources()).toEqual(sources);
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname)).toEqual(["/assets/consent", "/assets/data-sources"]);
  expect(fetcher.mock.calls[0][1]?.cache).toBe("no-store");
  for (const [, options] of fetcher.mock.calls) expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer synthetic-token");
});

it("invalidates after successful no-content consent writes and preserves API errors", async () => {
  const invalidate = vi.spyOn(client, "invalidateApiCache");
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => new Response(null, { status: 204 }));
  await expect(postAssetConsent()).resolves.toBeUndefined();
  await expect(deleteAssetConsent()).resolves.toBeUndefined();
  expect(fetcher.mock.calls.map(([, options]) => options?.method)).toEqual(["POST", "DELETE"]);
  expect(invalidate).toHaveBeenCalledTimes(2);
  fetcher.mockResolvedValueOnce(Response.json({ detail: { code: "asset_consent_required" } }, { status: 403 }));
  await expect(postAssetConsent()).rejects.toMatchObject({ status: 403, payload: { code: "asset_consent_required" } });
  expect(invalidate).toHaveBeenCalledTimes(2);
});
