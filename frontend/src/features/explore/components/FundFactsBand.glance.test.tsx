import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatPercent, formatRupees } from "@/lib/format";
import type { Schema } from "../../individual-fund/fixtures/schema";
import { exploreCopy, exploreGlanceCopy as copy, explorePerformanceCopy as performance } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import ready from "../fixtures/overview_glance_ready.json";
import golden from "../fixtures/overview.json";
import { overviewSchema } from "../types";
import type { OverviewResult } from "../types";
import { FundFactsBand } from "./FundFactsBand";
import type { FundFactsBandProps } from "./FundFactsBand.props";
import { monthLabel } from "./MonthPicker";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
function variant(change: (value: OverviewResult) => void): OverviewResult {
  const value = structuredClone(checked(overviewSchema, ready)); change(value); return checked(overviewSchema, value);
}
function show(value: OverviewResult = checked(overviewSchema, ready)) {
  const props: FundFactsBandProps = { facts: value.facts, asOf: value.as_of, glance: value.glance };
  return renderInShell(<FundFactsBand {...props} />);
}
function tile(key: string) {
  const element = screen.getByTestId("ex-fund-facts").querySelector(`[data-testid="ex-fund-tile"][data-key="${key}"]`);
  expect(element).not.toBeNull(); return within(element as HTMLElement);
}
const valueOf = (key: string) => tile(key).getByTestId("ex-fund-tile-value");
const subOf = (key: string) => tile(key).getByTestId("ex-fund-tile-sub");

it("T1 keeps all nine tiles in S25 order", () => {
  show(); expect(screen.getAllByTestId("ex-fund-tile").map(element => element.getAttribute("data-key")))
    .toEqual(["nav", "size", "cost", "rank", "return3y", "riskometer", "range", "min_sip", "benchmark"]);
});
it("T2 shows the stored category rank with its three year basis", () => {
  show(); expect(tile("rank").getByText(exploreCopy.fund.rank)).toBeInTheDocument();
  expect(valueOf("rank").textContent).toBe(fill(copy.rankValue, { rank: 1, peers: 44 }));
  expect(subOf("rank").textContent).toBe(copy.rankBasis);
});
it("T3 hides rank when the switch is off", () => {
  show(variant(v => { v.glance.category_rank = null; }));
  const band = screen.getByTestId("ex-fund-facts"); expect(band.querySelector('[data-key="rank"]')).toBeNull();
  expect(band).not.toHaveTextContent(exploreCopy.fund.rank);
});
it("T4 explains both unavailable rank reasons", () => {
  for (const reason of ["not_ranked", "history_under_3_years"] as const) {
    const view = show(variant(v => { v.glance.category_rank = { status: "unavailable", reason }; }));
    expect(valueOf("rank").textContent).toBe("—"); expect(subOf("rank").textContent).toBe(copy.rankReasons[reason]); view.unmount();
  }
});
it("T5 shows the riskometer word and source month", () => {
  show(); expect(tile("riskometer").getByText(exploreCopy.fund.riskometer)).toBeInTheDocument();
  expect(valueOf("riskometer").textContent).toBe(ready.glance.riskometer);
  expect(subOf("riskometer").textContent).toBe(monthLabel(ready.glance.riskometer_as_of));
});
it("T6 keeps a missing riskometer as a dash without a subline", () => {
  show(variant(v => { v.glance.riskometer = null; v.glance.riskometer_as_of = null; }));
  expect(valueOf("riskometer").textContent).toBe("—"); expect(tile("riskometer").queryByTestId("ex-fund-tile-sub")).toBeNull();
});
it("T7 shows the minimum SIP and lumpsum in rupees", () => {
  show(); expect(tile("min_sip").getByText(exploreCopy.fund.minimumSip)).toBeInTheDocument();
  expect(valueOf("min_sip").textContent).toBe(formatRupees("100.00"));
  expect(subOf("min_sip").textContent).toBe(fill(copy.minSipLumpsum, { amount: formatRupees("500.00") }));
});
it("T8 omits the lumpsum subline when missing and keeps a missing SIP as a dash", () => {
  for (const minSip of [null, "100.00"]) {
    const view = show(variant(v => { v.glance.min_sip = minSip; v.glance.min_lumpsum = null; }));
    expect(valueOf("min_sip").textContent).toBe(minSip === null ? "—" : formatRupees(minSip));
    expect(tile("min_sip").queryByTestId("ex-fund-tile-sub")).toBeNull(); view.unmount();
  }
});
it("T9 says beats for a positive benchmark difference", () => {
  show(); expect(tile("benchmark").getByText(copy.benchmarkLabel)).toBeInTheDocument();
  expect(valueOf("benchmark").textContent).toBe(ready.glance.benchmark.label);
  expect(subOf("benchmark").textContent).toBe(fill(copy.beatsBy, { pct: formatPercent("3.1000", { digits: 1 }) }));
});
it("T10 moves a negative benchmark sign into trails", () => {
  show(variant(v => { if (v.glance.benchmark.status === "ready") v.glance.benchmark.difference_pts = "-1.2000"; }));
  expect(subOf("benchmark").textContent).toBe(fill(copy.trailsBy, { pct: formatPercent("1.2000", { digits: 1 }) }));
});
it("T11 says level when the rounded difference has no sign", () => {
  expect(formatPoints("0.0400", { digits: 1 })).not.toMatch(/^[+-]/);
  show(variant(v => { if (v.glance.benchmark.status === "ready") v.glance.benchmark.difference_pts = "0.0400"; }));
  expect(subOf("benchmark").textContent).toBe(copy.levelWith);
});
it("T12 explains every unavailable benchmark reason", () => {
  const reasons = {
    no_category_benchmark: performance.benchmarkReasons.no_category_benchmark,
    benchmark_history_short: performance.benchmarkReasons.benchmark_history_short,
    history_under_3_years: copy.benchmarkReasons.history_under_3_years,
    no_prices: performance.unavailable.no_prices,
    benchmark_stale: performance.benchmarkReasons.benchmark_stale,
    price_data_invalid: performance.unavailable.no_prices,
  } as const;
  for (const reason of Object.keys(reasons) as (keyof typeof reasons)[]) {
    const view = show(variant(v => { v.glance.benchmark = { status: "unavailable", reason }; }));
    expect(valueOf("benchmark").textContent).toBe("—"); expect(subOf("benchmark").textContent).toBe(reasons[reason]); view.unmount();
  }
});
// T13: tenTimes uses string arithmetic: append "0" to the whole rupees of
// formatRupees(nav), never Number(). The builder must keep decimal strings exact.
it("T13 explains NAV prices with a separate decorative information icon", () => {
  show(); const band = screen.getByTestId("ex-fund-facts"); const note = within(band).getByTestId("ex-fund-nav-note");
  expect(note.textContent).toBe(fill(copy.navPriceNote, { nav: formatRupees("84.21"), tenTimes: formatRupees("840") }));
  const icon = [...band.querySelectorAll('[aria-hidden="true"]')].find(element => element.textContent === "ⓘ");
  expect(icon).toBeDefined(); expect(note.contains(icon ?? null)).toBe(false);
});
it("T14 uses the generic NAV note for a small or missing price", () => {
  for (const nav of ["0.4000", null]) {
    const view = show(variant(v => { v.facts.nav = nav; }));
    expect(screen.getByTestId("ex-fund-nav-note").textContent).toBe(copy.navPriceNoteGeneric); view.unmount();
  }
});
it("T15 keeps the NAV note but adds no glance tiles without the optional prop", () => {
  const overview = checked(overviewSchema, golden);
  renderInShell(<FundFactsBand facts={overview.facts} asOf={overview.as_of} />);
  const band = screen.getByTestId("ex-fund-facts");
  for (const key of ["rank", "riskometer", "min_sip", "benchmark"]) expect(band.querySelector(`[data-key="${key}"]`)).toBeNull();
  expect(within(band).getByTestId("ex-fund-nav-note")).toBeInTheDocument();
});
it("T16 carries benchmark direction in words without a colour tone", () => {
  for (const difference of ["3.1000", "-1.2000"]) {
    const view = show(variant(v => { if (v.glance.benchmark.status === "ready") v.glance.benchmark.difference_pts = difference; }));
    const element = screen.getByTestId("ex-fund-facts").querySelector('[data-key="benchmark"]');
    expect(element).not.toBeNull(); expect(element).not.toHaveAttribute("data-tone"); expect(element?.querySelector("[data-tone]")).toBeNull(); view.unmount();
  }
});
it("T17 shows no score", () => {
  show(); const band = screen.getByTestId("ex-fund-facts"); expect(band).not.toHaveTextContent(/\bscore\b/i);
  expect(band.querySelector('[data-testid^="ex-score-"]')).toBeNull();
});
it("T18 keeps the glance words neutral", () => {
  show(); expect(screen.getByTestId("ex-fund-facts")).not.toHaveTextContent(/\b(best|worst|buy|sell|avoid|recommend\w*|good|bad)\b/i);
});
