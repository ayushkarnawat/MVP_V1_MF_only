import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import * as hooks from "./hooks";
import dashboard from "./fixtures/re_dashboard_family.json";
import empty from "./fixtures/re_empty.json";

vi.mock("../individual-fund/useFundSection", () => ({ useFundPageScope: () => "combined" }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

it("hooks return loading, ready, empty, error, unavailable states", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockResolvedValueOnce(Response.json(dashboard));
  const { result } = renderHook(() => hooks.useRealEstateDashboard());
  expect(result.current.status).toBe("loading");
  await waitFor(() => expect(result.current.status).toBe("ready"));
  fetcher.mockResolvedValueOnce(Response.json(empty));
  act(() => result.current.retry());
  await waitFor(() => expect(result.current.status).toBe("empty"));
  const partial = { ...dashboard, tiles: { ...dashboard.tiles, current_value: null } };
  fetcher.mockResolvedValueOnce(Response.json(partial));
  act(() => result.current.retry());
  await waitFor(() => expect(result.current.status).toBe("unavailable"));
  expect(result.current.data).toEqual(partial);
  fetcher.mockResolvedValueOnce(Response.json({ detail: "Missing" }, { status: 404 }));
  act(() => result.current.retry());
  await waitFor(() => expect(result.current.status).toBe("error"));
  expect(result.current.error).toMatchObject({ status: 404 });
});

it("wraps property, growth, past and nullable lookup routes", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async url => Response.json(
    url.includes("/growth") ? { points: [] } : url.includes("/past?") ? { properties: [] } : url.includes("/properties/") ? { property: dashboard.properties[0] } : url.includes("/estimate?") ? { estimate: null } : null,
  ));
  const query = { pin: "411045", type: "flat", anchor_value: "7500000", anchor_date: "2021-06-15" } as const;
  const duty = { state_code: "MH", property_kind: "residential", area_kind: "urban", buyer_kind: "joint", price: "7500000" } as const;
  const { result } = renderHook(() => ({ property: hooks.useProperty("a/b"), growth: hooks.usePropertyGrowth("a/b"), past: hooks.useRealEstatePast(), estimate: hooks.useRealEstateEstimate(query), pin: hooks.usePinInfo("999999"), duty: hooks.useStampDuty(duty) }));
  await waitFor(() => expect(result.current.duty.status).toBe("empty"));
  expect(result.current.property.status).toBe("ready");
  for (const resource of [result.current.growth, result.current.past, result.current.estimate, result.current.pin]) expect(resource.status).toBe("empty");
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname)).toEqual(expect.arrayContaining(["/real-estate/properties/a%2Fb", "/real-estate/properties/a%2Fb/growth", "/real-estate/past", "/real-estate/estimate", "/places/pin/999999", "/real-estate/stamp-duty"]));
  fetcher.mockClear();
  renderHook(() => { hooks.useRealEstateEstimate(null); hooks.usePinInfo(null); hooks.useStampDuty(null); });
  expect(fetcher).not.toHaveBeenCalled();
});
