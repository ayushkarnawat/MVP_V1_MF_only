import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import { getGoldBenchmark, getGoldSplits, postGoldPaymentCorrection, postGoldPriceOverride, postGoldReminder } from "./api";

afterEach(() => vi.restoreAllMocks());
it("uses the exact scoped benchmark and encoded split URLs", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json({}));
  await getGoldBenchmark("member one");
  await getGoldSplits("holding/id");
  expect(fetcher.mock.calls.map(([url]) => String(url))).toEqual([
    expect.stringContaining("/gold/benchmark?scope=member+one"),
    expect.stringContaining("/gold/holdings/holding%2Fid/splits"),
  ]);
});
it("preserves decimal strings and reminder discriminants in POST bodies", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json({}));
  const bodies = [
    { amount_paid: "9007199254740993.01", as_of: "2026-09-30" },
    { source: "jeweller_quote" as const, value: "835392.5496", as_of: "2026-09-30" },
    { kind: "redemption_asked" as const, held: false },
    { kind: "snooze" as const, date: "2026-12-30" },
  ];
  await postGoldPaymentCorrection("holding/id", bodies[0] as { amount_paid: string; as_of: string });
  await postGoldPriceOverride("holding/id", { source: "jeweller_quote", value: "835392.5496", as_of: "2026-09-30" });
  await postGoldReminder("holding/id", { kind: "redemption_asked", held: false });
  await postGoldReminder("holding/id", { kind: "snooze", date: "2026-12-30" });
  expect(fetcher.mock.calls.map(([, init]) => init?.body)).toEqual(bodies.map(body => JSON.stringify(body)));
  expect(fetcher.mock.calls.every(([url, init]) => String(url).includes("holding%2Fid") && init?.method === "POST")).toBe(true);
});
