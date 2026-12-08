import { fireEvent, screen, within } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { invalidateApiCache } from "@/lib/apiClient";
import type { Schema } from "@/features/individual-fund/fixtures/schema";
import { exploreCopy as copy, exploreRiskCopy, exploreManagerCopy } from "./exploreCopy";
import { riskSchema, managerSchema, schemeDetailsSchema, overviewSchema, calcSeriesSchema, summarySchema } from "./types";
import notHeld from "../individual-fund/fixtures/summary_not_held.json";
import overview from "./fixtures/overview.json";
import series from "./fixtures/calc_series.json";
import risk from "./fixtures/risk.json";
import manager from "./fixtures/manager.json";
import details from "./fixtures/scheme_details.json";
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
const fill = (template: string, values: Record<string, string | number>) => template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const summary = checked(summarySchema, structuredClone(notHeld));
beforeEach(() => {
  invalidateApiCache();
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockImplementation(async url => {
    const path = new URL(String(url), "http://localhost").pathname;
    if (path.endsWith("/summary")) return Response.json(summary);
    if (path.endsWith("/overview")) { const value = structuredClone(overview); value.scheme_id = summary.scheme.id; return Response.json(checked(overviewSchema, value)); }
    if (path.endsWith("/calc-series")) { const value = structuredClone(series); value.scheme_id = summary.scheme.id; return Response.json(checked(calcSeriesSchema, value)); }
    if (path.endsWith("/risk")) { const value = structuredClone(risk); value.scheme_id = summary.scheme.id; return Response.json(checked(riskSchema, value)); }
    if (path.endsWith("/manager")) { const value = structuredClone(manager); value.scheme_id = summary.scheme.id; return Response.json(checked(managerSchema, value)); }
    if (path.endsWith("/scheme-details")) { const value = structuredClone(details); value.scheme_id = summary.scheme.id; return Response.json(checked(schemeDetailsSchema, value)); }
    if (path.endsWith("/consent")) return Response.json({ document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted: false });
    if (path.endsWith("/portfolio-fit")) return Response.json({ status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" });
    return Response.json({ status: "unavailable", reason: "not_computed_yet" });
  }));
});
afterEach(() => { invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
function mount() {
  return renderInShell(<Routes><Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} /></Routes>, { path: `/explore/funds/${summary.scheme.id}` });
}
async function openTab(label: string, id: string) {
  fireEvent.click(await screen.findByRole("tab", { name: (n: string) => n === label }));
  const panel = document.getElementById(id); expect(panel).not.toBeNull(); expect(panel).toBeVisible(); return within(panel!);
}
it("M1 mounts risk and valuation in the Risk panel", async () => {
  mount(); const panel = await openTab(copy.tabs.risk, "ex-fund-panel-risk");
  expect(await panel.findByTestId("ex-risk-card")).toBeInTheDocument(); expect(await panel.findByTestId("ex-risk-valuation")).toBeInTheDocument();
});
it("M2 mounts managers in the Fund Manager panel", async () => {
  mount(); const panel = await openTab(copy.tabs.fundManager, "ex-fund-panel-fund-manager");
  expect(await panel.findByTestId("ex-mgr-card")).toBeInTheDocument();
});
it("M3 mounts facts, exit load and taxation in the Scheme Details panel", async () => {
  mount(); const panel = await openTab(copy.tabs.schemeDetails, "ex-fund-panel-scheme-details");
  for (const id of ["ex-facts-card", "ex-facts-exit", "ex-facts-tax"]) expect(await panel.findByTestId(id)).toBeInTheDocument();
});
it("M4 passes the summary plan and fund house to the risk and manager sections", async () => {
  mount(); const riskPanel = await openTab(copy.tabs.risk, "ex-fund-panel-risk");
  expect(await riskPanel.findByText(fill(exploreRiskCopy.peersSub, { plan: summary.scheme.plan! }))).toBeInTheDocument();
  const managerPanel = await openTab(copy.tabs.fundManager, "ex-fund-panel-fund-manager");
  const roles = await managerPanel.findAllByTestId("ex-mgr-role");
  expect(roles[0].textContent).toBe(fill(exploreManagerCopy.roleLine, { role: manager.managers[0].role, amc: summary.scheme.amc_name! }));
});
