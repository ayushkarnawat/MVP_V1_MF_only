import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import * as api from "./api";

afterEach(() => { vi.restoreAllMocks(); });
it("uses property detail contracts, encoding ids and preserving decimal strings", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async (_url, init) =>
    init?.method === "DELETE" ? new Response(null, { status: 204 }) : Response.json({}));
  const invalidate = vi.spyOn(client, "invalidateApiCache");
  await api.patchPropertyLoan("a/b", "c/d", { borrower_share_pct: "42.1234" });
  await api.deletePropertyLoan("a/b", "c/d");
  await api.getReadyReckoner("a/b", "B");
  await api.postReadyReckoner("a/b", { rate: "12500.123456", unit: "sqm", area_basis: "carpet", zone: "B" });
  await api.postReadyReckonerUse("a/b", { value: "10000000.25", on: "2026-12-11" });
  await api.getPropertyReminders("a/b");
  await api.getReminderSettings();
  const settings = { kinds: [{ kind: "rent_renewal", in_app: true, email: false }] } as const;
  await api.putReminderSettings({ kinds: [...settings.kinds] });
  expect(fetcher.mock.calls.map(([url, init]) => [new URL(url).pathname + new URL(url).search, init?.method ?? "GET"])).toEqual([
    ["/real-estate/properties/a%2Fb/loan/c%2Fd", "PATCH"], ["/real-estate/properties/a%2Fb/loan/c%2Fd", "DELETE"],
    ["/real-estate/properties/a%2Fb/ready-reckoner?zone_code=B", "GET"], ["/real-estate/properties/a%2Fb/ready-reckoner", "POST"],
    ["/real-estate/properties/a%2Fb/ready-reckoner/use", "POST"], ["/real-estate/properties/a%2Fb/reminders", "GET"],
    ["/assets/reminder-settings", "GET"], ["/assets/reminder-settings", "PUT"],
  ]);
  expect(JSON.parse(String(fetcher.mock.calls[0][1]?.body))).toEqual({ borrower_share_pct: "42.1234" });
  expect(JSON.parse(String(fetcher.mock.calls[7][1]?.body))).toEqual(settings);
  expect(invalidate).toHaveBeenCalledTimes(5);
});
it("does not invalidate on rejected deletion or settings save", async () => {
  vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json({ detail: "failure" }, { status: 422 }));
  const invalidate = vi.spyOn(client, "invalidateApiCache");
  await expect(api.deletePropertyLoan("a", "b")).rejects.toMatchObject({ status: 422 });
  await expect(api.putReminderSettings({ kinds: [] })).rejects.toMatchObject({ status: 422 });
  expect(invalidate).not.toHaveBeenCalled();
});
