import { fireEvent, screen, within } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { invalidateApiCache } from "@/lib/apiClient";
import type { Schema } from "../individual-fund/fixtures/schema";
import { exploreCopy as copy } from "./exploreCopy";
import { overviewSchema, rollingStatsSchema, expenseHistorySchema } from "./types";
import type { OverviewResult, SummaryResponse } from "./types";
import notHeld from "../individual-fund/fixtures/summary_not_held.json";
import overview from "./fixtures/overview.json";
import readyOverview from "./fixtures/overview_report_ready.json";
import rolling from "./fixtures/rolling_stats.json";
import expenses from "./fixtures/expenses.json";
import series from "./fixtures/calc_series.json";
import { ExploreFundPage } from "./ExploreFundPage";

vi.mock("./fundTabs", async () => {
  const { exploreCopy: copy } = await import("./exploreCopy");
  return { fundTabs: [
    { key: "overview", label: copy.tabs.overview, ready: true },
    { key: "portfolio", label: copy.tabs.portfolio, ready: true },
    { key: "performance", label: copy.tabs.performance, ready: true },
    { key: "risk", label: copy.tabs.risk, ready: true },
    { key: "aum-flows", label: copy.tabs.aumFlows, ready: true },
    { key: "fund-manager", label: copy.tabs.fundManager, ready: true },
    { key: "expenses", label: copy.tabs.expenses, ready: true },
    { key: "news", label: copy.tabs.news, ready: true },
    { key: "scheme-details", label: copy.tabs.schemeDetails, ready: true },
  ] };
});
function checked<T>(schema: Schema<T>, value: unknown): T { const errors = schema.check(value, "$"); if (errors.length) throw new Error(errors.join("\n")); return value as T; }
let summary: SummaryResponse;
let overviewPayload: OverviewResult;
beforeEach(() => {
  invalidateApiCache(); summary = notHeld as SummaryResponse; overviewPayload = checked(overviewSchema, readyOverview);
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockImplementation(async url => {
    const path = new URL(String(url), "http://localhost").pathname;
    if (path.endsWith("/summary")) return Response.json(summary);
    if (path.endsWith("/overview")) return Response.json(checked(overviewSchema, { ...overviewPayload, scheme_id: summary.scheme.id }));
    if (path.endsWith("/rolling-stats")) return Response.json(checked(rollingStatsSchema, { ...rolling, scheme_id: summary.scheme.id }));
    if (path.endsWith("/expense-history")) return Response.json(checked(expenseHistorySchema, { ...expenses, scheme_id: summary.scheme.id }));
    if (path.endsWith("/calc-series")) return Response.json({ ...series, scheme_id: summary.scheme.id });
    if (path.endsWith("/consent")) return Response.json({ document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted: false });
    if (path.endsWith("/portfolio-fit")) return Response.json({ status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" });
    return Response.json({ status: "unavailable", reason: "not_computed_yet" });
  }));
});
afterEach(() => { invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
function mount() { return renderInShell(<Routes><Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} /></Routes>, { path: `/explore/funds/${summary.scheme.id}` }); }
async function panel(key: string) {
  const element = await screen.findByRole("tabpanel", { name: (n: string) => n === copy.tabs[key as "overview" | "performance" | "expenses"] });
  expect(element.id).toBe(`ex-fund-panel-${key}`); return element;
}
it("mounts the overview extras with context immediately under the report before other sections", async () => {
  mount(); const element = await panel("overview"); const scope = within(element);
  const report = await scope.findByTestId("ex-ov-report"); const context = await scope.findByTestId("ex-ov-context");
  expect(await scope.findByTestId("ex-ov-changed")).toBeInTheDocument();
  expect(report.compareDocumentPosition(context) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  const sections = element.querySelectorAll('section, figure, [data-testid="ex-fund-facts"], [data-testid="ex-fund-fit-slot"], [data-testid="ex-fund-calc-slot"], [data-testid="ex-ov-changed"]');
  for (const section of sections) {
    if (report.contains(section) || context.contains(section) || section.contains(report) || section.contains(context)) continue;
    expect(context.compareDocumentPosition(section) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  }
});
it("keeps the original overview visible while extras are not computed", async () => {
  overviewPayload = checked(overviewSchema, overview); mount(); const element = await panel("overview"); const scope = within(element);
  expect(await scope.findByText(copy.fund.glance)).toBeInTheDocument();
  for (const id of ["ex-ov-report", "ex-ov-context", "ex-ov-changed"]) expect(scope.queryByTestId(id)).not.toBeInTheDocument();
});
it("mounts rolling returns and the NAV range inside Performance", async () => {
  mount(); await screen.findByTestId("ex-fund-tabs"); fireEvent.click(screen.getByRole("tab", { name: (n: string) => n === copy.tabs.performance }));
  const scope = within(await panel("performance")); expect(await scope.findByTestId("ex-perf-rolling")).toBeInTheDocument(); expect(await scope.findByTestId("ex-perf-nav-range")).toBeInTheDocument();
});
it("mounts expense history and its long-run illustration inside Expenses", async () => {
  mount(); await screen.findByTestId("ex-fund-tabs"); fireEvent.click(screen.getByRole("tab", { name: (n: string) => n === copy.tabs.expenses }));
  const scope = within(await panel("expenses")); expect(await scope.findByTestId("ex-exp-card")).toBeInTheDocument(); expect(await scope.findByTestId("ex-exp-long-run")).toBeInTheDocument();
});
