import { afterEach, describe, expect, it, vi } from "vitest";
import { API_BASE_URL, invalidateApiCache } from "@/lib/apiClient";
import { fundPageApi } from "./api";
import { debtFunds } from "./fixtures/debtFund";

vi.mock("../auth/session", () => ({ getToken: () => "synthetic-debt-token" }));
afterEach(() => vi.unstubAllGlobals());

describe("fundPageApi debt composition", () => {
  it("reads every additive field without converting Decimal strings", async () => {
    invalidateApiCache();
    const body = debtFunds.corporate.composition;
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(body)));
    vi.stubGlobal("fetch", fetchMock);
    const controller = new AbortController();
    await expect(fundPageApi.composition(body.scheme_id, controller.signal)).resolves.toEqual(body);
    expect(fetchMock.mock.calls[0][0]).toBe(`${API_BASE_URL}/fund-page/${body.scheme_id}/portfolio-composition`);
    expect(fetchMock.mock.calls[0][1].signal).toBe(controller.signal);
    expect(typeof body.debt_profile?.ytm).toBe("string");
    expect(typeof body.allocation_rating?.[0].percentage).toBe("string");
    expect(typeof body.bond_top10?.[0].ytm).toBe("string");
  });
});
