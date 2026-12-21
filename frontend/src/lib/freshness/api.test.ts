import { afterEach, describe, expect, it, vi } from "vitest";
import { API_BASE_URL, ApiError } from "../apiClient";
import { getFreshness } from "./api";
import { fxPriyaOutdated } from "./fixtures";

vi.mock("@/features/auth/session", () => ({ getToken: () => null }));
afterEach(() => vi.unstubAllGlobals());
describe("freshness API", () => {
  it("gets_the_account_response_with_settings_and_no_scope_filter", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify(fxPriyaOutdated)));
    vi.stubGlobal("fetch", fetcher);
    expect(await getFreshness()).toEqual(fxPriyaOutdated);
    expect(fetcher.mock.calls[0][0]).toBe(`${API_BASE_URL}/freshness`);
    expect(fetcher.mock.calls[0][1].cache).toBe("no-store");
  });
  it("propagates_http_errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response('{}', { status: 401 })));
    await expect(getFreshness()).rejects.toBeInstanceOf(ApiError);
  });
});
