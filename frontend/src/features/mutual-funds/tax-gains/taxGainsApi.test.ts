import { afterEach, expect, it, vi } from "vitest";
import { API_BASE_URL } from "../../../lib/apiClient";
import { getTaxGains, getTaxYears } from "./taxGainsApi";
import { report } from "../fixtures/taxGainsFixtures";
vi.mock("../../auth/session", () => ({ getToken: () => "tax-test-token" }));
afterEach(() => vi.unstubAllGlobals());
it.each([["family", "/household/aggregate"], ["member 1", "/household-members/member%201"]])("reads scoped gains for %s with a tax year", async (scope, path) => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(report.data))); vi.stubGlobal("fetch", fetch);
  expect(await getTaxGains(scope, "2026-27")).toEqual(report.data);
  expect(fetch.mock.calls[0][0]).toBe(`${API_BASE_URL}${path}/tax-gains?tax_year=2026-27`);
  expect(new Headers(fetch.mock.calls[0][1].headers).get("Authorization")).toBe("Bearer tax-test-token");
});
it("leaves the year to the server when omitted and reads available rule years", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(report.data))).mockResolvedValueOnce(new Response(JSON.stringify({ available_years: ["2026-27"] }))); vi.stubGlobal("fetch", fetch);
  await getTaxGains("family"); expect(fetch.mock.calls[0][0]).toBe(`${API_BASE_URL}/household/aggregate/tax-gains`);
  expect(await getTaxYears()).toEqual(["2026-27"]); expect(fetch.mock.calls[1][0]).toBe(`${API_BASE_URL}/tax-gains/years`);
});
