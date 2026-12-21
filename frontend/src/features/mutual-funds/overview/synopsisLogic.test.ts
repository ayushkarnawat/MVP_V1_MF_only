import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it, vi } from "vitest";
import * as apiClient from "../../../lib/apiClient";
import { getPortfolioSynopsis } from "../api";
import { familyView, onePriya, singleFundAsha, staleAsha, casAndMfCentral, priyaMfCentralOnly } from "../fixtures/synopsis";
import { ladderHeightPx, ladderLinePx, navChip, smallLine, sourceLine, staleLine, trimPercent } from "./synopsisLogic";
import { holdings } from "../fixtures";

it("ladder_height_matches_the_mock_values", () => {
  for (const [pct, px] of [["23.1", 44], ["17.7", 34.6], ["1.8", 7.1], ["0.9", 5.6]] as const) expect(ladderHeightPx(pct, "23.1")).toBe(px);
  expect(ladderLinePx("2", "23.1")).toBe(7.5);
  expect(ladderHeightPx("0", "0")).toBe(4);
});
it("source_line_single_cas", () => expect(sourceLine(familyView.data.sources, false)).toBe("From your CAS statements up to 31 Oct 2026"));
it("source_line_single_mfcentral_has_fetched_word", () => expect(sourceLine(priyaMfCentralOnly.data.sources, true)).toBe("From MF Central, fetched 28 Nov 2026"));
it("source_line_mixed_groups_names_with_and", () => expect(sourceLine(casAndMfCentral.data.sources, false)).toBe("Rahul and Asha: CAS up to 31 Oct · Priya: MF Central, 28 Nov"));
it("small_line_three_two_listed_plus_one_more", () => {
  const view = smallLine(familyView.data.small_holdings, "Sharma family");
  expect(view).toMatchObject({ kind: "some", heading: "3 funds under 2%", detail: "· ₹1.94 L together, 4.0% of your portfolio", more: 1 });
  expect(view.items.map(item => item.fund_name)).toEqual(["Theta Small Cap Fund", "Zeta Liquid Fund"]);
});
it("small_line_none_names_the_smallest", () => expect(smallLine(onePriya.data.small_holdings, "Priya Sharma")).toMatchObject({ kind: "none", heading: "None of Priya's 4 funds is under 2%.", detail: "Smallest: Delta Large & Mid Cap Fund, 15.9%" }));
it("small_line_one_fund", () => expect(smallLine(singleFundAsha.data.small_holdings, "Asha Sharma")).toMatchObject({ kind: "one", heading: "With one fund, nothing is under 2%." }));
it("nav_chip_uses_the_oldest_valued_nav_date_and_is_null_without_one", () => {
  const row = holdings()[0];
  expect(navChip([{ ...row, current_nav_date: "2026-11-28" }, { ...row, current_nav_date: "2026-11-25" }, { ...row, current_nav_date: "2026-01-01", nav_unavailable: true }, { ...row, current_nav_date: "2026-02-01", current_value: null }])).toBe("NAV 25 Nov");
  expect(navChip([])).toBeNull();
  expect(navChip([{ ...row, current_nav_date: null }])).toBeNull();
});
it("trim_percent", () => {
  expect(trimPercent("7.0")).toBe("7%");
  expect(trimPercent("6.1000")).toBe("6.1%");
  expect(trimPercent("0.0000")).toBe("0%");
});
it("stale_line_one_member_and_two_members", () => {
  expect(staleLine([])).toBeNull();
  expect(staleLine(staleAsha.data.stale)).toEqual({ heading: "Asha's data is 57 days old", detail: "(statement up to 29 Sep 2026), so their part of these numbers may be out of date.", actions: [{ memberId: "asha", label: "Update Asha's data →" }] });
  expect(staleLine([...staleAsha.data.stale, { member_id: "rahul", name: "Rahul Sharma", days: 40, last_date: "2026-10-16" }])).toEqual({ heading: "Asha's data is 57 days old; Rahul's data is 40 days old", detail: "Their parts of these numbers may be out of date.", actions: [{ memberId: "asha", label: "Update Asha's data →" }, { memberId: "rahul", label: "Update Rahul's data →" }] });
});
it("copy_has_no_pp", () => {
  const copy = readFileSync(resolve("src/features/mutual-funds/overview/synopsisCopy.ts"), "utf8");
  expect(copy).not.toMatch(/\bpp\b|\bher\b|\bhis\b|N\/A|\u2014/);
});

it("fixtures_supply_the_approved_spread_and_member_contracts", () => {
  expect(familyView.data.plan_split?.direct.pct).toBe("78");
  expect(familyView.data.sips.monthly_total).toBe("42000");
  expect(onePriya.data.plan_split?.direct.pct).toBe("100");
  expect(onePriya.data.sips.monthly_total).toBe("15000");
  expect(singleFundAsha.data.sips.active_count).toBe(0);
  expect(familyView.data.small_holdings.items.map(item => item.member_names)).toEqual([["Rahul"], ["Asha"], ["Priya"]]);
});

it("synopsis_api_uses_the_existing_insights_route_and_forwards_abort", async () => {
  const body = { synopsis: familyView.data, empty: false };
  const fetch = vi.spyOn(apiClient, "cachedFetch").mockImplementation(async () => new Response(JSON.stringify(body), { status: 200 }));
  const signal = new AbortController().signal;
  try {
    expect(await getPortfolioSynopsis({ viewMode: "aggregate", memberId: null }, signal)).toEqual(body);
    expect(fetch).toHaveBeenLastCalledWith(`${apiClient.API_BASE_URL}/household/aggregate/portfolio-insights?include=synopsis`, expect.objectContaining({ signal }));
    await getPortfolioSynopsis({ viewMode: "member", memberId: "member 1" }, signal);
    expect(fetch).toHaveBeenLastCalledWith(`${apiClient.API_BASE_URL}/household-members/member%201/portfolio-insights?include=synopsis`, expect.objectContaining({ signal }));
  } finally { fetch.mockRestore(); }
});
