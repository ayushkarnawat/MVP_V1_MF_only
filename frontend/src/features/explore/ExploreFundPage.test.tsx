import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { invalidateApiCache } from "@/lib/apiClient";
import { exploreCopy as copy } from "./exploreCopy";
import { fundTabs } from "./fundTabs";
import type { SummaryResponse } from "./types";
import notHeld from "../individual-fund/fixtures/summary_not_held.json";
import held from "./fixtures/summary_held.json";
import overview from "./fixtures/overview.json";
import series from "./fixtures/calc_series.json";
import { ExploreFundPage } from "./ExploreFundPage";

let summary: SummaryResponse;
let overviewState: "ready" | "loading" | "error";
let seriesState: "ready" | "loading" | "error";
beforeEach(() => {
  invalidateApiCache(); summary = notHeld as SummaryResponse; overviewState = "ready"; seriesState = "ready";
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockImplementation(async url => {
    const path = new URL(String(url), "http://localhost").pathname;
    if (path.endsWith("/summary")) return Response.json(summary);
    if (path.endsWith("/overview")) {
      if (overviewState === "loading") return new Promise<Response>(() => {});
      if (overviewState === "error") throw new TypeError("fixture overview failure");
      return Response.json({ ...overview, scheme_id: summary.scheme.id });
    }
    if (path.endsWith("/calc-series")) {
      if (seriesState === "loading") return new Promise<Response>(() => {});
      if (seriesState === "error") throw new TypeError("fixture series failure");
      return Response.json({ ...series, scheme_id: summary.scheme.id });
    }
    if (path.endsWith("/consent")) return Response.json({ document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted: false });
    if (path.endsWith("/portfolio-fit")) return Response.json({ status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" });
    return Response.json({ status: "unavailable", reason: "not_computed_yet" });
  }));
});
afterEach(() => { invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
function mount() {
  renderInShell(<Routes><Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} /></Routes>, { path: `/explore/funds/${summary.scheme.id}` });
}
it("opens a not-held fund directly with public facts and both slots", async () => {
  mount();
  expect(await screen.findByTestId("ex-fund-page")).toBeInTheDocument();
  expect(await screen.findByTestId("ex-fund-facts")).toBeInTheDocument();
  expect(screen.getByTestId("ex-fund-header")).toHaveTextContent(copy.notHeld);
  expect(screen.getByTestId("ex-fund-fit-slot")).toBeInTheDocument();
  expect(screen.getByTestId("ex-fund-calc-slot")).toBeInTheDocument();
});
it("opens a held fund without redirecting or losing its holding tiles", async () => {
  summary = held as SummaryResponse; mount();
  expect(await screen.findByTestId("ex-fund-held-badge")).toHaveTextContent(copy.alreadyHeld);
  expect(await screen.findByTestId("tile-value-figure")).toBeInTheDocument();
  expect(screen.getByTestId("ex-fund-facts")).toBeInTheDocument();
});
it("keeps the header and tabs visible while the overview loads", async () => {
  overviewState = "loading"; mount();
  expect(await screen.findByTestId("ex-fund-header")).toBeInTheDocument();
  expect(screen.getByTestId("ex-fund-tabs")).toBeInTheDocument();
  expect(screen.getAllByRole("status").length).toBeGreaterThan(0);
  expect(screen.queryByTestId("ex-fund-facts")).not.toBeInTheDocument();
});
it("keeps an overview failure local and retries without losing the header", async () => {
  overviewState = "error"; mount();
  const alert = await screen.findByRole("alert");
  expect(screen.getByTestId("ex-fund-header")).toBeInTheDocument();
  expect(screen.getByTestId("ex-fund-tabs")).toBeInTheDocument();
  overviewState = "ready";
  fireEvent.click(within(alert).getByRole("button"));
  expect(await screen.findByTestId("ex-fund-facts")).toBeInTheDocument();
});
it("renders only ready tabs and keeps keyboard focus inside them", async () => {
  mount();
  const strip = await screen.findByTestId("ex-fund-tabs");
  const tabs = within(strip).getAllByRole("tab");
  expect(tabs.map(tab => tab.textContent)).toEqual(fundTabs.filter(tab => tab.ready).map(tab => tab.label));
  for (const tab of fundTabs.filter(tab => !tab.ready)) expect(within(strip).queryByText(tab.label)).not.toBeInTheDocument();
  // Owner 8 Dec: Portfolio, Performance and Risk stayed hidden until X4 filled them; they show from X4 integration on.
  for (const label of ["Portfolio", "Performance", "Risk"]) expect(within(strip).getByRole("tab", { name: label })).toBeInTheDocument();
  tabs[0].focus(); fireEvent.keyDown(tabs[0], { key: "ArrowRight" });
  expect(tabs[1 % tabs.length]).toHaveFocus();
  fireEvent.keyDown(tabs[1 % tabs.length], { key: "Home" }); expect(tabs[0]).toHaveFocus();
});
it("keeps hidden regions absent from the complete page with default flags", async () => {
  mount(); await screen.findByTestId("ex-fund-facts");
  for (const text of [copy.fund.score, copy.fund.rank, copy.fund.reportCard, copy.fund.whatChanged]) expect(screen.queryByText(text, { exact: false })).not.toBeInTheDocument();
  // ex-variant-unranked-note is excluded: the X1-20 variants packet (states table: "IDCW selected | current option is IDCW |
  // the unranked note appears") ties it to the selected option, not the rank flag; it explains why that option is never ranked.
  expect(document.querySelector('[data-testid*="score"], [data-testid*="rank"]:not([data-testid="ex-variant-unranked-note"]), [data-testid*="report-card"], [data-testid*="what-changed"]')).toBeNull();
});
it("keeps the calculator tile absent while its series loads", async () => {
  seriesState = "loading"; mount();
  await screen.findByTestId("ex-fund-facts");
  expect(within(screen.getByTestId("ex-fund-calc-slot")).getByRole("status")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-calc-tile")).not.toBeInTheDocument();
});
it("keeps the calculator tile absent when its series request fails", async () => {
  seriesState = "error"; mount();
  await screen.findByTestId("ex-fund-facts");
  expect(await within(screen.getByTestId("ex-fund-calc-slot")).findByRole("alert")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-calc-tile")).not.toBeInTheDocument();
});
it("F13 mounts the Fit card in the Overview fit slot", async () => {
  mount();
  const slot = await screen.findByTestId("ex-fund-fit-slot");
  expect(await within(slot).findByTestId("ex-fit-consent")).toBeInTheDocument();
});
it("F13 mounts the calculator tile in the Overview calc slot and opens the calculator on the Performance tab", async () => {
  mount();
  const slot = await screen.findByTestId("ex-fund-calc-slot");
  const tile = await within(slot).findByTestId("ex-calc-tile");
  fireEvent.click(within(tile).getByRole("button", { name: copy.calculator.open }));
  expect(screen.getByRole("tab", { name: copy.tabs.performance })).toHaveAttribute("aria-selected", "true");
  const panel = document.getElementById("ex-fund-panel-performance")!;
  expect(panel).toBeVisible();
  expect(await within(panel).findByTestId("ex-calc-card")).toBeInTheDocument();
});
it("B5 moves focus to the calculator heading after Open calculator, and names the tab list", async () => {
  mount();
  const slot = await screen.findByTestId("ex-fund-calc-slot");
  const tile = await within(slot).findByTestId("ex-calc-tile");
  expect(screen.getByRole("tablist", { name: copy.fund.tabsLabel })).toBeInTheDocument();
  fireEvent.click(within(tile).getByRole("button", { name: copy.calculator.open }));
  const panel = document.getElementById("ex-fund-panel-performance")!;
  const heading = await within(panel).findByRole("heading", { name: copy.calculator.title });
  await waitFor(() => expect(document.activeElement).toBe(heading));
});

it("fund_page_opens_tab_from_query", async () => {
  renderInShell(<Routes><Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} /></Routes>, {
    path: `/explore/funds/${summary.scheme.id}?tab=portfolio`,
  });
  await screen.findByTestId("ex-fund-tabs");
  expect(screen.getByRole("tab", { name: copy.tabs.portfolio })).toHaveAttribute("aria-selected", "true");
  expect(screen.getByRole("tab", { name: copy.tabs.overview })).toHaveAttribute("aria-selected", "false");
});

it("fund_page_unknown_tab_uses_default", async () => {
  renderInShell(<Routes><Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} /></Routes>, {
    path: `/explore/funds/${summary.scheme.id}?tab=nonexistent`,
  });
  await screen.findByTestId("ex-fund-tabs");
  expect(screen.getByRole("tab", { name: copy.tabs.overview })).toHaveAttribute("aria-selected", "true");
});
