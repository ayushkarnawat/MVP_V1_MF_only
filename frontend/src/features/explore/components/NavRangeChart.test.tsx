import { fireEvent, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { renderInShell } from "@/shell/testing";
import { formatDate, formatPercent } from "@/lib/format";
import { formatNav } from "../../individual-fund/fundFormat";
import type { Schema } from "../../individual-fund/fixtures/schema";
import { explorePerformanceCopy as copy } from "../exploreCopy";
import { exploreTerms } from "../exploreTerms";
import { rollingStatsSchema, navRangeReadySchema, rollingUnavailableSchema } from "../types";
import golden from "../fixtures/rolling_stats.json";
import { NavRangeChart } from "./NavRangeChart";

const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
const payload = checked(rollingStatsSchema, golden); if (payload.status !== "ready") throw new Error("ready fixture required");
const range = checked(navRangeReadySchema, payload.nav_range);
it("shows a named range figure, caption, current NAV and term tip", async () => {
  renderInShell(<NavRangeChart range={range} />); const figure = screen.getByTestId("ex-perf-nav-range"); expect(figure.tagName).toBe("FIGURE");
  expect(within(figure).getAllByRole("img")).toHaveLength(1); expect(within(figure).getByRole("img", { name: (n: string) => n === copy.rangeChartName })).toBeInTheDocument();
  expect(figure.querySelector("figcaption")?.textContent).toBe(copy.rangeCaption);
  for (const text of [copy.rangeTitle, fill(copy.rangeText, { low: formatNav(range.low_52_week), high: formatNav(range.high_52_week) }), fill(copy.todayLine, { nav: formatNav(range.nav), pct: formatPercent("4.58", { digits: 1 }) }), copy.navNote]) expect(screen.getByText(text)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: (n: string) => n.includes(copy.rangeTitle) })); expect(await screen.findByText(exploreTerms.nav)).toBeInTheDocument();
});
it("dates both ends of the range", () => {
  renderInShell(<NavRangeChart range={range} />); expect(screen.getByText(fill(copy.rangeDates, { low: formatDate(range.low_date), high: formatDate(range.high_date) }))).toBeInTheDocument();
});
it("says when NAV is at its high without a below-high claim", () => {
  const value = structuredClone(golden); value.nav_range.pct_below_high = "0.00"; value.nav_range.nav = value.nav_range.high_52_week;
  const payload = checked(rollingStatsSchema, value); if (payload.status !== "ready") throw new Error("ready");
  renderInShell(<NavRangeChart range={payload.nav_range} />);
  expect(screen.getByText(fill(copy.todayAtHigh, { nav: formatNav(value.nav_range.nav) }))).toBeInTheDocument(); expect(screen.getByTestId("ex-perf-nav-range").textContent).not.toContain("below high");
});
it("explains missing range prices without a figure", () => {
  const { container } = renderInShell(<NavRangeChart range={checked(rollingUnavailableSchema, { status: "unavailable", reason: "no_prices_in_52_weeks" })} />);
  expect(screen.getByTestId("ex-perf-nav-range-unavailable").textContent).toBe(copy.unavailable.no_prices_in_52_weeks); expect(container.querySelector("figure")).toBeNull();
});
it("shows no score or rank and never relies on tone alone", () => {
  const { container } = renderInShell(<NavRangeChart range={range} />); expect(screen.getByTestId("ex-perf-nav-range").textContent).not.toMatch(/\b(rank|score)\b/i);
  expect(container.querySelector('[data-testid^="ex-score-"]')).toBeNull(); for (const item of container.querySelectorAll("[data-tone]")) expect(item.textContent).toMatch(/[+−\-▲▼=≠]/);
});
