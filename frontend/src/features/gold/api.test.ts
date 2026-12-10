import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import * as session from "../auth/session";
import * as api from "./api";
import dashboard from "./fixtures/gold_dashboard_family.json";
import detail from "./fixtures/gold_holding_sgb.json";

afterEach(() => { client.invalidateApiCache(); vi.restoreAllMocks(); });

it("api uses cachedFetch GET with member id or aggregate route", async () => {
  vi.spyOn(session, "getToken").mockReturnValue("synthetic-token");
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json(dashboard));
  const signal = new AbortController().signal;
  const member = "00000000-0000-0000-0000-000000000065";
  expect(await api.getGoldDashboard("combined", signal)).toEqual(dashboard);
  await api.getGoldDashboard(member);
  await api.getGoldPast("combined");
  await api.getGoldPast(member);
  await api.getGoldHolding("a/b");
  await api.getGoldReminders("a/b");
  await api.searchSgbSeries("2023 & III");
  await api.getGoldRates("2026-01-01", "2026-02-01", "22k");
  expect(fetcher.mock.calls.map(([url]) => new URL(url).pathname + new URL(url).search)).toEqual([
    "/gold/dashboard?scope=combined", "/gold/dashboard?scope=" + member,
    "/gold/past?scope=combined", "/gold/past?scope=" + member,
    "/gold/holdings/a%2Fb", "/gold/holdings/a%2Fb/reminders", "/gold/sgb-series?q=2023+%26+III",
    "/metals/rates?metal=gold&from=2026-01-01&to=2026-02-01&purity=22k",
  ]);
  expect(fetcher.mock.calls[0][1]?.signal).toBe(signal);
  for (const [, options] of fetcher.mock.calls) expect(new Headers(options?.headers).get("Authorization")).toBe("Bearer synthetic-token");
});

it("writes string decimals and invalidates only successful writes", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json(detail));
  const invalidate = vi.spyOn(client, "invalidateApiCache");
  const body = { gold_type: "physical", name: "Synthetic coins", quantity: "10.125", acquired_on: "2026-01-01", amount_paid: "100000.25" } as const;
  expect(await api.addGoldHolding(body)).toEqual(detail);
  await api.patchGoldHolding("a/b", { pledged: true });
  await api.postGoldPriceOverride("a/b", { value: "150000.50", as_of: "2026-09-30" });
  expect(fetcher.mock.calls.map(([url, options]) => [new URL(url).pathname, options?.method])).toEqual([
    ["/gold/holdings", "POST"], ["/gold/holdings/a%2Fb", "PATCH"], ["/gold/holdings/a%2Fb/price-override", "POST"],
  ]);
  expect(JSON.parse(String(fetcher.mock.calls[0][1]?.body))).toEqual(body);
  expect(new Headers(fetcher.mock.calls[0][1]?.headers).get("Content-Type")).toBe("application/json");
  expect(invalidate).toHaveBeenCalledTimes(3);
  fetcher.mockResolvedValueOnce(Response.json({ detail: "Invalid value" }, { status: 422 }));
  await expect(api.patchGoldHolding("id", {})).rejects.toMatchObject({ status: 422, payload: "Invalid value" });
  expect(invalidate).toHaveBeenCalledTimes(3);
});
