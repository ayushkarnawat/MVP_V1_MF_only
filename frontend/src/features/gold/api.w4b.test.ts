import { afterEach, expect, it, vi } from "vitest";
import * as client from "@/lib/apiClient";
import * as api from "./api";
import type { GoldLockerIn } from "./types";
import locker from "./fixtures/gold_locker_rows.json";

afterEach(() => { client.invalidateApiCache(); vi.restoreAllMocks(); });
it("uses the merged scheme, rough, capture and locker contracts with decimal strings", async () => {
  const fetcher = vi.spyOn(client, "cachedFetch").mockImplementation(async () => Response.json({ prompts: [], schemes: [], holdings: [] }));
  await api.searchGoldSchemes("gold & fund");
  await api.getGoldRoughPrompts("member/a");
  await api.quickCaptureGold({ member_id: "member-a", grams: "100 to 250 g" });
  await api.refineGoldRoughEntry({ member_id: "member-a", fine_grams: "7.4425", part_of_rough: false });
  await api.saveGoldLocker({ pieces: locker.pieces as GoldLockerIn["pieces"], refinement: { "member-a": true } });
  expect(fetcher.mock.calls.map(([url, init]) => [new URL(url).pathname + new URL(url).search, init?.method ?? "GET"])).toEqual([
    ["/gold/schemes?q=gold+%26+fund", "GET"], ["/gold/rough-prompts?member_id=member%2Fa", "GET"],
    ["/gold/quick-capture", "POST"], ["/gold/rough-refine", "POST"], ["/gold/locker", "POST"],
  ]);
  expect(JSON.parse(String(fetcher.mock.calls[2][1]?.body))).toEqual({ member_id: "member-a", grams: "100 to 250 g" });
  expect(JSON.parse(String(fetcher.mock.calls[3][1]?.body))).toEqual({ member_id: "member-a", fine_grams: "7.4425", part_of_rough: false });
  expect(JSON.parse(String(fetcher.mock.calls[4][1]?.body))).toEqual({ pieces: locker.pieces, refinement: { "member-a": true } });
});
