import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { expect, it } from "vitest";
import { expenseHistorySchema, schemeDetailsSchema, holdingsMonthsSchema, holdingsChangesSchema, rollingStatsSchema, riskSchema, aumFlowsSchema, managerSchema, overviewSchema, sectorHistorySchema, fundUpdatesSchema, scoreSchema, methodologySchema } from "../types";
import type { ReportCard } from "../types";

const ROOT = process.cwd();
const read = (name: string) => JSON.parse(readFileSync(resolve(ROOT, `src/features/explore/fixtures/${name}.json`), "utf8"));
const fixtures = { expenses: expenseHistorySchema, scheme_details: schemeDetailsSchema, holdings_months: holdingsMonthsSchema, holdings_changes: holdingsChangesSchema, rolling_stats: rollingStatsSchema, risk: riskSchema, aum_flows: aumFlowsSchema, manager: managerSchema, overview: overviewSchema, sector_history: sectorHistorySchema, updates: fundUpdatesSchema, score: scoreSchema };
const reasons = {
  expenses: ["no_ter_history"], holdings_months: ["no_holdings", "before_history_start", "not_disclosed", "no_equity_holdings"],
  holdings_changes: ["no_holdings", "before_history_start", "not_disclosed", "no_equity_holdings"],
  rolling_stats: ["no_prices", "prices_stale", "price_data_invalid", "no_prices_in_52_weeks"],
  risk: ["metrics_not_ready", "history_under_24_months"], aum_flows: ["no_aum"], manager: ["no_manager_data"],
  sector_history: ["no_holdings"], updates: ["no_updates"], score: ["score_off"],
};
for (const [name, schema] of Object.entries(fixtures)) {
  it(`${name} satisfies its strict wire contract`, () => { expect(schema.check(read(name), name)).toEqual([]); });
  const backend = resolve(ROOT, `../backend/tests/golden/explore/${name}.json`);
  // The frontend-only mirror has no backend goldens.
  it.skipIf(!existsSync(backend))(`${name} is a byte-identical backend golden`, () => {
    expect(readFileSync(resolve(ROOT, `src/features/explore/fixtures/${name}.json`))).toEqual(readFileSync(backend));
  });
  it(`${name} rejects extra top-level fields and invalid status`, () => {
    for (const patch of [{ extra: true }, { status: "maybe" }]) expect(schema.check({ ...read(name), ...patch }, name).length).toBeGreaterThan(0);
  });
  it(`${name} rejects a decimal sent as a number`, () => {
    const value = read(name);
    switch (name) {
      case "expenses": value.direct.latest = 1; break;
      case "scheme_details": value.facts.min_sip.value = 1; break;
      // The month envelope has no decimals: a numeric ISO month is invalid instead.
      case "holdings_months": value.months[0].month = 1; break;
      case "holdings_changes": value.thresholds.change_pct = 1; break;
      case "rolling_stats": value.nav_range.nav = 1; break;
      case "risk": value.metrics[0].value = 1; break;
      case "aum_flows": value.latest.aum = 1; break;
      case "manager": value.managers[0].tenure_years = 1; break;
      case "overview": value.facts.nav = 1; break;
      case "sector_history": value.months[0].sectors[0].weight = 1; break;
      // updates carries no decimals: a numeric occurred_on date is invalid instead.
      case "updates": value.items[0].occurred_on = 1; break;
      case "score": value.bars[0].score = 1; break;
    }
    expect(schema.check(value, name).length).toBeGreaterThan(0);
  });
}
for (const [name, variants] of Object.entries(reasons)) {
  const schema = fixtures[name as keyof typeof reasons];
  it(`${name} accepts every unavailable reason`, () => {
    for (const reason of variants) {
      const value = { status: "unavailable", reason };
      expect(schema.check(value, name)).toEqual([]);
      if (name === "holdings_months" || name === "holdings_changes") {
        expect(schema.check({ ...value, month: "2026-07-01" }, name)).toEqual([]);
        expect(schema.check({ ...value, month: null }, name).length).toBeGreaterThan(0);
      }
    }
    expect(schema.check({ status: "unavailable", reason: "other" }, name).length).toBeGreaterThan(0);
  });
}
it("accepts each scheme facts and tax unavailable reason", () => {
  for (const reason of ["no_source", "nothing_extracted"]) {
    expect(schemeDetailsSchema.check({ ...read("scheme_details"), facts: { status: "unavailable", reason }, tax: { status: "unavailable", reason: "no_tax_rule" } }, "details")).toEqual([]);
  }
});
it("accepts report sections with every unavailable reason and rejects an unknown one", () => {
  for (const reason of ["not_computed_yet", "pool_under_minimum", "no_previous_month"]) {
    const unavailable = { status: "unavailable", reason };
    expect(overviewSchema.check({ ...read("overview"), report_card: unavailable, what_changed: unavailable, numbers_with_context: unavailable }, "overview")).toEqual([]);
  }
  expect(overviewSchema.check({ ...read("overview"), report_card: { status: "unavailable", reason: "other" } }, "overview").length).toBeGreaterThan(0);
});
it("accepts a handwritten ready report with one tag of each kind", () => {
  const level = { status: "ready", band: "middle", word: "Average", pct: "50", peers: 10, small_peer_group: false } as const;
  const report: ReportCard = {
    status: "ready", pool: { size: 10, flag: "none", category_key: "flexi_cap", plan: "direct" }, idcw_growth_twin: false,
    bands: [{ code: "middle", min_pct: "35" }], tags: [
      { ...level, key: "consistency", basis: "rolling_3y_vs_category_benchmark", wins: 7, total: 12, window_months: 36 },
      { ...level, key: "returns", basis: "ret_3y" },
      { key: "risk", status: "ready", band: null, word: "High", pct: null, peers: null, small_peer_group: false, basis: "riskometer" },
      { key: "manager", status: "ready", tenure_years: "4.5", manager_count: 1, basis: "tenure" },
      { key: "cost", status: "unavailable", reason: "no_cost_data" },
    ],
  };
  expect(overviewSchema.check({ ...read("overview"), report_card: report }, "overview")).toEqual([]);
});
it("sector history checks nested decimals and both vs-category shapes", () => {
  const ready = read("sector_history");
  for (const patch of [{ asset_mix: { ...ready.months[0].asset_mix, cash: 4 } }, { market_cap: { ...ready.months[0].market_cap, mid: 20 } }, { source: "other" }]) {
    expect(sectorHistorySchema.check({ ...ready, months: [{ ...ready.months[0], ...patch }] }, "sectors").length).toBeGreaterThan(0);
  }
  expect(sectorHistorySchema.check({ ...ready, rotation: { ...ready.rotation, sectors: [{ sector: "IT", changes: [1] }] } }, "sectors").length).toBeGreaterThan(0);
  expect(sectorHistorySchema.check({ ...ready, history_from: null }, "sectors")).toEqual([]);
  for (const reason of ["pool_under_minimum", "no_equity_holdings", "metrics_not_ready"]) {
    expect(sectorHistorySchema.check({ ...ready, vs_category: { status: "unavailable", reason, pool_size: 2 } }, "sectors")).toEqual([]);
  }
  expect(sectorHistorySchema.check({ ...ready, vs_category: { status: "unavailable", reason: "other", pool_size: 2 } }, "sectors").length).toBeGreaterThan(0);
  expect(sectorHistorySchema.check({ ...ready, vs_category: { ...ready.vs_category, sectors: [{ ...ready.vs_category.sectors[0], difference: 1 }] } }, "sectors").length).toBeGreaterThan(0);
});
it("updates pins kinds, codes, origins and string-or-integer facts", () => {
  const ready = read("updates");
  const item = ready.items[0];
  expect(fundUpdatesSchema.check({ ...ready, kind: "portfolio" }, "updates")).toEqual([]);
  // "other" is a news kind but not a filter kind.
  expect(fundUpdatesSchema.check({ ...ready, kind: "other" }, "updates").length).toBeGreaterThan(0);
  expect(fundUpdatesSchema.check({ ...ready, kind_counts: { ...ready.kind_counts, extra: 1 } }, "updates").length).toBeGreaterThan(0);
  for (const patch of [{ origin: "blog" }, { kind: "gossip" }, { code: "ter_flat" }, { facts: { month: true } }, { facts: { from: 0.95 } }, { facts: [] }]) {
    expect(fundUpdatesSchema.check({ ...ready, items: [{ ...item, ...patch }] }, "updates").length).toBeGreaterThan(0);
  }
  expect(fundUpdatesSchema.check({ ...ready, items: [{ ...item, origin: "unifolio", code: "portfolio_move", facts: { month: "2026-10-01", new: 3, exited: 2 }, url: null }] }, "updates")).toEqual([]);
});
it("score pins states, reasons, text keys, bands, bar keys and nested decimals", () => {
  const ready = read("score");
  const bar = ready.bars[0];
  const notScored = { ...ready, state: "not_scored", reason: "small_group", text_key: "not_scored.small_group", score: null,
    band: null, score_as_of: null, methodology_version: null, category: null, plan: null, rank: null, peer_count: null,
    peer_scores: [], previous: null, change: null, display_only: {},
    bars: ready.bars.map((entry: typeof bar) => ({ ...entry, score: null, raw: null })) };
  expect(scoreSchema.check(notScored, "score")).toEqual([]);
  for (const state of ["held", "provisional", "data_incomplete", "small_peer_group"]) {
    expect(scoreSchema.check({ ...ready, state, held_since: "2026-11-30", flags: ["provisional", "data_incomplete:hit"],
      incomplete_metrics: ["hit"] }, "score")).toEqual([]);
  }
  expect(scoreSchema.check({ ...ready, previous: { as_of: "2026-10-31", score: null, band: null } }, "score")).toEqual([]);
  for (const patch of [{ state: "great" }, { reason: "unknown" }, { text_key: "not_scored.other" }, { band: "Superb" },
    { plan: "retail" }, { rank: 1.5 }, { peer_scores: [70] }, { change: 1.2 }, { previous: { ...ready.previous, score: 76.5 } },
    { display_only: { max_drawdown: -12.3 } }, { bars: [{ ...bar, key: "alpha" }] }, { bars: [{ ...bar, weight: 20 }] },
    { bars: [{ ...bar, extra: true }] }, { scheme_id: "not-a-uuid" }]) {
    expect(scoreSchema.check({ ...ready, ...patch }, "score").length).toBeGreaterThan(0);
  }
  // Unavailable carries only score_off; any other reason is a contract break.
  expect(scoreSchema.check({ status: "unavailable", reason: "methodology_missing" }, "score").length).toBeGreaterThan(0);
});
it("methodology accepts a hand-built ready payload, methodology_missing and score_off only", () => {
  // No backend golden for the methodology: the payload is built from the MethodologyResult model.
  const ready = { status: "ready", methodology_version: "2.0",
    sections: [{ key: "how_the_score_works", title: "How the score works", paragraphs: ["One.", "- Two."] }] };
  expect(methodologySchema.check(ready, "methodology")).toEqual([]);
  expect(methodologySchema.check({ ...ready, sections: [] }, "methodology")).toEqual([]);
  expect(methodologySchema.check({ status: "unavailable", reason: "methodology_missing" }, "methodology")).toEqual([]);
  // Owner 8 Dec: the methodology route answers score_off while explore.score_visible is off.
  expect(methodologySchema.check({ status: "unavailable", reason: "score_off" }, "methodology")).toEqual([]);
  for (const value of [{ ...ready, extra: true }, { ...ready, methodology_version: 2 },
    { ...ready, sections: [{ ...ready.sections[0], paragraphs: [1] }] }, { ...ready, sections: [{ key: "k", title: "T" }] },
    { status: "unavailable", reason: "other" }, { status: "unavailable", reason: "score_off", extra: true }]) {
    expect(methodologySchema.check(value, "methodology").length).toBeGreaterThan(0);
  }
});
