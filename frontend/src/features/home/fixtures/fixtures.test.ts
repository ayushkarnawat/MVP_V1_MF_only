import { existsSync, readdirSync, readFileSync } from "fs";
import { resolve } from "path";
import { describe, expect, it } from "vitest";
import type { WealthSeriesResponse } from "../types";
import { FIXTURE_NAMES, fixture } from "./index";

// The contract guard: if the backend moves a field, the regenerated fixtures stop matching these
// lists and this test fails before any page does. Keep the lists in step with types.ts.
const ENVELOPE = ["scope", "member_id", "nav_as_of", "partial", "missing_funds", "computed_at"];
const EXTRAS: Record<string, string[]> = {
  summary: [
    "display_name", "greeting", "scope_label", "change_amount", "change_pct", "direction", "status_phrase",
    "since_label", "since_date", "top_contributor", "top_contributor_scheme_id", "members_connected", "members_total", "data_line",
    "has_holdings", "total_value", "members",
  ],
  wealth: [
    "period", "start", "end", "clamped", "empty", "points", "start_value", "end_value", "net_contributions",
    "change_amount", "change_pct", "change_method", "benchmark",
  ],
  allocation: ["source", "approximate", "total_value", "classes", "covered_pct", "mix_as_of", "by_category_pct", "holdings_as_of", "members"],
  movers: [
    "requested_view", "view", "fell_back", "estimated", "coverage_pct", "net_change", "net_pct",
    "previous_value", "previous_nav_date", "gains", "losses", "others_count", "others_change",
  ],
  worth: ["cards", "unavailable", "state"],
  benchmarks: ["options", "recommended_index", "reason"],
};
const CARD_ONLY = new Set(["worth_band_drop.json", "worth_weak_v2.json"]);
// The backend envelope gained `not_counted` (debt P5 Task 4, 4 Dec); the wealth routes leave it out while it is
// empty (response_model_exclude_defaults), every other Home route always sends it.
const notCounted = (group: string, body: Record<string, unknown>) =>
  group !== "wealth" || "not_counted" in body ? ["not_counted"] : [];

describe("Home golden fixtures", () => {
  it("has the existing 31 fixtures plus the GRE Home allocation fixture", () => {
    expect(FIXTURE_NAMES).toHaveLength(32);
    expect(FIXTURE_NAMES).toContain("home_allocation_gre");
    expect(FIXTURE_NAMES).toContain("worth_concentration_with_earlier");
    expect(FIXTURE_NAMES).toContain("worth_weak_v2");
    expect(FIXTURE_NAMES).toContain("worth_band_drop");
    for (const name of ["summary_statement_priced_fund", "wealth_1m_fund_sold_in_period", "wealth_1m_statement_priced_fund", "wealth_custom_past_range"]) {
      expect(FIXTURE_NAMES).toContain(name);
    }
  });

  // Guard against the copy going stale: when the backend set is in the checkout, every file in it has an identical copy here.
  const BACKEND = resolve("../backend/tests/fixtures/home");
  it.skipIf(!existsSync(BACKEND))("matches the backend's generated set file for file", () => {
    const backend = readdirSync(BACKEND).filter(file => file.endsWith(".json")).sort();
    expect(backend.map(file => file.slice(0, -5))).toEqual(FIXTURE_NAMES.filter(name => name !== "home_allocation_gre"));
    for (const file of backend) {
      const here = JSON.parse(readFileSync(resolve("src/features/home/fixtures", file), "utf8"));
      const there = JSON.parse(readFileSync(resolve(BACKEND, file), "utf8"));
      // Scorer v2's two worth goldens are one card on the backend (test_worth_scorer_v2 checks a single card);
      // the copy here wraps that same card in a full worth response, so the card itself must be identical.
      if (CARD_ONLY.has(file)) expect(here.cards, file).toEqual([there]);
      else expect(here, file).toEqual(there);
    }
  });

  it("throws for a name that does not exist", () => {
    expect(() => fixture("nope")).toThrow("unknown Home fixture: nope");
  });

  it("returns a copy, so a test can change it without affecting another", () => {
    const first = fixture<{ total_value: string }>("summary_family");
    first.total_value = "changed";
    expect(fixture<{ total_value: string }>("summary_family").total_value).toBe("5212.00");
  });

  it.each(FIXTURE_NAMES)("%s has exactly the contract's fields", name => {
    const group = name === "home_allocation_gre" ? "allocation" : name.split("_")[0];
    const body = fixture<Record<string, unknown>>(name);
    const greFields = name === "home_allocation_gre"
      ? ["by_source", "tracked_wealth", "footnotes", "rough_entry_count", "performance_value", "performance_excluded_value"]
      : [];
    expect(Object.keys(body).sort()).toEqual([...ENVELOPE, ...notCounted(group, body), ...EXTRAS[group], ...greFields].sort());
  });

  it("adds the GRE fields without changing the family fixture", () => {
    const {
      by_source, tracked_wealth, footnotes, rough_entry_count,
      performance_value, performance_excluded_value, ...family
    } = fixture<Record<string, unknown>>("home_allocation_gre");
    expect(family).toEqual(fixture("allocation_family"));
    expect(by_source).toEqual({
      equity: { mutual_funds: "2200.00" },
      debt: { mutual_funds: "2002.00" },
      gold: { manual: "600.00", mf_folios: "310.00", gold_inside_other_funds: "100.00" },
      real_estate: { manual: "0.00" },
      others: {},
    });
    expect(tracked_wealth).toBe("5212.00");
    expect(footnotes).toEqual(["rough_entries", "includes 1 rough entry"]);
    expect(rough_entry_count).toBe(1);
    expect(performance_value).toBe("4612.00");
    expect(performance_excluded_value).toBe("600.00");
  });

  it("serialises money and percentages as strings and dates as ISO text", () => {
    const summary = fixture<Record<string, unknown>>("summary_family");
    for (const key of ["change_amount", "change_pct", "total_value"]) expect(typeof summary[key]).toBe("string");
    const wealth = fixture<WealthSeriesResponse>("wealth_1m_family_benchmark");
    expect(wealth.points.every(point => typeof point.value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(point.date))).toBe(true);
    expect(wealth.benchmark?.points.every(point => typeof point.pct === "string")).toBe(true);
    expect(summary.computed_at).toMatch(/Z$/);
  });
});
