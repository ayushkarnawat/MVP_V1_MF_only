import { afterEach, expect, it, vi } from "vitest";
import { API_BASE_URL } from "../../../lib/apiClient";
import { runWhatIf, saveWhatIfNote, searchFunds } from "./whatIfApi";
import { comparePdf, fundSearchResults } from "../fixtures/whatIfFixtures";
vi.mock("../../auth/session", () => ({ getToken: () => "whatif-test-token" }));
afterEach(() => vi.unstubAllGlobals());
it("posts decimal strings without coercion and forwards abort", async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(comparePdf.response))); vi.stubGlobal("fetch", fetch);
  const signal = new AbortController().signal;
  expect(await runWhatIf(comparePdf.request, signal)).toEqual(comparePdf.response);
  const [url, init] = fetch.mock.calls[0]; expect(url).toBe(`${API_BASE_URL}/what-if`);
  expect(init.method).toBe("POST"); expect(init.signal).toBe(signal); expect(JSON.parse(init.body)).toEqual(comparePdf.request);
  expect(new Headers(init.headers).get("Authorization")).toBe("Bearer whatif-test-token");
});
it("does not search one character; preserves unranked server results", async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(fundSearchResults))); vi.stubGlobal("fetch", fetch);
  expect(await searchFunds("a")).toEqual([]); expect(fetch).not.toHaveBeenCalled();
  expect(await searchFunds("cap")).toEqual(fundSearchResults);
  expect(String(fetch.mock.calls[0][0])).toContain("/what-if/funds?q=cap");
});
it("saves only a note and preserves the server navigation target", async () => {
  const result = { note_id: "n1", link: "/portfolio/mutual-funds/journal?note=n1" };
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(result))); vi.stubGlobal("fetch", fetch);
  const body = { request: comparePdf.request, as: "note" as const };
  expect(await saveWhatIfNote(body)).toEqual(result);
  expect(fetch.mock.calls[0][0]).toBe(`${API_BASE_URL}/what-if/save`);
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual(body);
});
