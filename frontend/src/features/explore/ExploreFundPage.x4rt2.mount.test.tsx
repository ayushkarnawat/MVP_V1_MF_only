import { fireEvent, screen, within } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { invalidateApiCache } from "@/lib/apiClient";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import { exploreCopy as copy } from "./exploreCopy";
import type { SummaryResponse } from "./types";
import { aumFlowsSchema, calcSeriesSchema, fitConsentSchema, fitSchema, holdingsChangesSchema, holdingsMonthsSchema, overviewSchema, sectorHistorySchema, summarySchema } from "./types";
import notHeld from "../individual-fund/fixtures/summary_not_held.json";
import overview from "./fixtures/overview.json";
import series from "./fixtures/calc_series.json";
import months from "./fixtures/holdings_months.json";
import changes from "./fixtures/holdings_changes.json";
import sectors from "./fixtures/sector_history.json";
import aum from "./fixtures/aum_flows.json";
import { ExploreFundPage } from "./ExploreFundPage";

vi.mock("./fundTabs", async () => {
  const { exploreCopy } = await import("./exploreCopy");
  return { fundTabs: [
    { key: "overview", label: exploreCopy.tabs.overview, ready: true },
    { key: "portfolio", label: exploreCopy.tabs.portfolio, ready: true },
    { key: "performance", label: exploreCopy.tabs.performance, ready: true },
    { key: "risk", label: exploreCopy.tabs.risk, ready: true },
    { key: "aum-flows", label: exploreCopy.tabs.aumFlows, ready: true },
    { key: "fund-manager", label: exploreCopy.tabs.fundManager, ready: true },
    { key: "expenses", label: exploreCopy.tabs.expenses, ready: true },
    { key: "news", label: exploreCopy.tabs.news, ready: true },
    { key: "scheme-details", label: exploreCopy.tabs.schemeDetails, ready: true },
  ] };
});
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
let summary: SummaryResponse;
beforeEach(() => {
  invalidateApiCache(); summary = checked(summarySchema, structuredClone(notHeld));
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockImplementation(async url => {
    const path = new URL(String(url), "http://localhost").pathname;
    if (path.endsWith("/summary")) return Response.json(summary);
    if (path.endsWith("/overview")) return Response.json(checked(overviewSchema, { ...structuredClone(overview), scheme_id: summary.scheme.id }));
    if (path.endsWith("/calc-series")) return Response.json(checked(calcSeriesSchema, { ...structuredClone(series), scheme_id: summary.scheme.id }));
    if (path.endsWith("/months")) return Response.json(checked(holdingsMonthsSchema, { ...structuredClone(months), scheme_id: summary.scheme.id }));
    if (path.endsWith("/holdings-changes")) return Response.json(checked(holdingsChangesSchema, { ...structuredClone(changes), scheme_id: summary.scheme.id }));
    if (path.endsWith("/sectors")) return Response.json(checked(sectorHistorySchema, { ...structuredClone(sectors), scheme_id: summary.scheme.id }));
    if (path.endsWith("/aum-flows")) return Response.json(checked(aumFlowsSchema, { ...structuredClone(aum), scheme_id: summary.scheme.id }));
    if (path.endsWith("/consent")) return Response.json(checked(fitConsentSchema, { document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted: false }));
    if (path.endsWith("/portfolio-fit")) return Response.json(checked(fitSchema, { status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" }));
    return Response.json({ status: "unavailable", reason: "not_computed_yet" });
  }));
});
afterEach(() => { invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
function mount() {
  return renderInShell(<Routes><Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} /></Routes>, { path: `/explore/funds/${summary.scheme.id}` });
}
it("M1 mounts the holdings tracker before allocation in the Portfolio panel", async () => {
  const { container } = mount();
  fireEvent.click(await screen.findByRole("tab", { name: (n: string) => n === copy.tabs.portfolio }));
  const panel = container.querySelector<HTMLElement>("#ex-fund-panel-portfolio")!;
  const tracker = await within(panel).findByTestId("ex-track-card");
  const allocation = await within(panel).findByTestId("ex-sector-card");
  expect(tracker.compareDocumentPosition(allocation) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});
it("M2 mounts the AUM section and its flows chart in the AUM and Flows panel", async () => {
  const { container } = mount();
  fireEvent.click(await screen.findByRole("tab", { name: (n: string) => n === copy.tabs.aumFlows }));
  const panel = container.querySelector<HTMLElement>("#ex-fund-panel-aum-flows")!;
  const card = await within(panel).findByTestId("ex-aum-card");
  expect(await within(card).findByTestId("ex-aum-flows")).toBeInTheDocument();
});
it("M3 never puts these research cards into the Overview panel", async () => {
  const { container } = mount();
  await screen.findByRole("tab", { name: (n: string) => n === copy.tabs.overview });
  const panel = container.querySelector<HTMLElement>("#ex-fund-panel-overview")!;
  const selector = '[data-testid^="ex-track-"], [data-testid^="ex-sector-"], [data-testid^="ex-aum-"]';
  expect(panel.querySelector(selector)).toBeNull();
  for (const label of [copy.tabs.portfolio, copy.tabs.aumFlows, copy.tabs.overview]) {
    fireEvent.click(screen.getByRole("tab", { name: (n: string) => n === label }));
    if (label === copy.tabs.portfolio) await within(container.querySelector<HTMLElement>("#ex-fund-panel-portfolio")!).findByTestId("ex-sector-card");
    if (label === copy.tabs.aumFlows) await within(container.querySelector<HTMLElement>("#ex-fund-panel-aum-flows")!).findByTestId("ex-aum-flows");
    expect(panel.querySelector(selector)).toBeNull();
  }
});
