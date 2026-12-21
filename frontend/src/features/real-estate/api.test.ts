import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import * as api from "./api";
import property from "./fixtures/re_property_valuation.json";

afterEach(() => { client.invalidateApiCache(); vi.restoreAllMocks(); });

it("api uses cachedFetch GET with member id or aggregate route", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json(property));
  const member = "00000000-0000-0000-0000-000000000065";
  await api.getRealEstateDashboard("combined");
  await api.getRealEstateDashboard(member);
  await api.getRealEstatePast("combined");
  await api.getRealEstatePast(member);
  await api.getProperty("a/b");
  await api.getPropertyGrowth("a/b");
  await api.getRealEstateEstimate({ pin: "411045", type: "flat", anchor_value: "7500000.25", anchor_date: "2021-06-15" });
  await api.getStampDuty({ state_code: "MH", property_kind: "residential", area_kind: "urban", buyer_kind: "joint", price: "7500000", rr_value: "8000000" });
  await api.getPinInfo("411045");
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname + new URL(url).search)).toEqual([
    "/real-estate/dashboard?scope=combined", "/real-estate/dashboard?scope=" + member,
    "/real-estate/past?scope=combined", "/real-estate/past?scope=" + member,
    "/real-estate/properties/a%2Fb", "/real-estate/properties/a%2Fb/growth",
    "/real-estate/estimate?pin=411045&type=flat&anchor_value=7500000.25&anchor_date=2021-06-15",
    "/real-estate/stamp-duty?state_code=MH&property_kind=residential&area_kind=urban&buyer_kind=joint&price=7500000&rr_value=8000000",
    "/places/pin/411045",
  ]);
  fetcher.mockResolvedValueOnce(Response.json(null));
  expect(await api.getPinInfo("999999")).toBeNull();
});

it("uses all write routes and invalidates after success", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json(property));
  const invalidate = vi.spyOn(client, "invalidateApiCache");
  const body = { type: "flat", pin: "411045", purchase_price: "7500000.25", purchase_month: "2021-06" } as const;
  await api.addProperty(body);
  await api.patchProperty("a/b", { value_mode: "follow_index" });
  await api.postPropertyValuation("a/b", { value: "13500000", as_of: "2026-09-30", source: "self" });
  await api.solveLoan({ amount: "5000000", rate: "8.5", months: 240 });
  await api.postPropertyLoan("a/b", { amount: "5000000", rate: "8.5", months: 240, first_emi_date: "2026-10-01" });
  await api.postPropertyRent("a/b", { amount: "45000", from_date: "2026-10-01" });
  await api.postRentCheck("a/b", { action: "vacant", from_date: "2026-10-01" });
  await api.postQuickCaptureProperty({ type: "flat", city: "Pune", value: "13500000" });
  expect(fetcher.mock.calls.map(([url, options]) => [new URL(url).pathname, options?.method])).toEqual([
    ["/real-estate/properties", "POST"], ["/real-estate/properties/a%2Fb", "PATCH"],
    ["/real-estate/properties/a%2Fb/valuations", "POST"], ["/loans/solve", "POST"],
    ["/real-estate/properties/a%2Fb/loan", "POST"], ["/real-estate/properties/a%2Fb/rent", "POST"],
    ["/real-estate/properties/a%2Fb/rent-check", "POST"], ["/assets/quick-capture", "POST"],
  ]);
  expect(JSON.parse(String(fetcher.mock.calls[0][1]?.body))).toEqual(body);
  expect(invalidate).toHaveBeenCalledTimes(8);
  fetcher.mockResolvedValueOnce(Response.json({ detail: "Property not found" }, { status: 404 }));
  await expect(api.getProperty("missing")).rejects.toMatchObject({ status: 404, payload: "Property not found" });
});
