import { afterEach, expect, it, vi } from "vitest";
import { API_BASE_URL, ApiError } from "../../lib/apiClient";
import { getFolioHealth, markSubmitted, dismissMissing } from "./api";
import { fxNeedsAttention } from "./fixtures";
vi.mock("../auth/session", () => ({ getToken: () => "fh-test-session" }));
afterEach(() => vi.unstubAllGlobals());
it("gets family or member scope, encodes view, sends auth and bypasses stale data", async () => {
  const fetcher = vi.fn().mockImplementation(() => Promise.resolve(new Response(JSON.stringify(fxNeedsAttention))));
  vi.stubGlobal("fetch", fetcher);
  expect(await getFolioHealth({})).toEqual(fxNeedsAttention);
  await getFolioHealth({ memberId: "member / one", view: "all" });
  await getFolioHealth({ view: "attention" });
  expect(fetcher.mock.calls.map(call => call[0])).toEqual([
    `${API_BASE_URL}/folio-health`, `${API_BASE_URL}/folio-health?member_id=member+%2F+one&view=all`, `${API_BASE_URL}/folio-health?view=attention`,
  ]);
  expect(new Headers(fetcher.mock.calls[0][1].headers).get("Authorization")).toBe("Bearer fh-test-session");
  expect(fetcher.mock.calls[0][1].cache).toBe("no-store");
});
it("posts encoded submitted and sold routes and accepts empty 204 bodies", async () => {
  const fetcher = vi.fn().mockImplementation(() => Promise.resolve(new Response(null, { status: 204 })));
  vi.stubGlobal("fetch", fetcher);
  await expect(markSubmitted("folio / one", "nominee_missing")).resolves.toBeUndefined();
  await expect(dismissMissing("folio / one")).resolves.toBeUndefined();
  expect(fetcher.mock.calls.map(call => call[0])).toEqual([
    `${API_BASE_URL}/folio-health/folio%20%2F%20one/nominee_missing/submitted`, `${API_BASE_URL}/folio-health/folio%20%2F%20one/missing/dismiss`,
  ]);
  expect(fetcher.mock.calls.map(call => call[1].method)).toEqual(["POST", "POST"]);
});
it("preserves read and mutation errors", async () => {
  vi.stubGlobal("fetch", vi.fn().mockImplementation(() => Promise.resolve(new Response('{"detail":"Not found"}', { status: 404 }))));
  await expect(getFolioHealth({})).rejects.toBeInstanceOf(ApiError);
  await expect(markSubmitted("f1", "kyc_action")).rejects.toMatchObject({ status: 404 });
  await expect(dismissMissing("f1")).rejects.toMatchObject({ status: 404 });
});
