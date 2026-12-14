import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "../individual-fund/fixtures/schema";
import notHeld from "../individual-fund/fixtures/summary_not_held.json";
import { exploreCopy as copy } from "./exploreCopy";
import overview from "./fixtures/overview.json";
import series from "./fixtures/calc_series.json";
import updates from "./fixtures/updates.json";
import score from "./fixtures/score.json";
import { calcSeriesSchema, fitConsentSchema, fitSchema, fundUpdatesSchema, overviewSchema, reportUnavailableSchema, scoreSchema, summarySchema } from "./types";
import type { ScoreUnavailable } from "./types";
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
const summary = checked(summarySchema, notHeld);
const ID = summary.scheme.id;
let scoreOff: boolean;
beforeEach(() => {
  invalidateApiCache(); scoreOff = false;
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockImplementation(async url => {
    const path = new URL(String(url), "http://localhost").pathname;
    if (path.endsWith("/summary")) return Response.json(summary);
    if (path.endsWith("/overview")) return Response.json(checked(overviewSchema, { ...structuredClone(overview), scheme_id: ID }));
    if (path.endsWith("/calc-series")) return Response.json(checked(calcSeriesSchema, { ...structuredClone(series), scheme_id: ID }));
    if (path.endsWith("/updates")) return Response.json(checked(fundUpdatesSchema, { ...structuredClone(updates), scheme_id: ID }));
    if (path.endsWith("/score")) {
      const off: ScoreUnavailable = { status: "unavailable", reason: "score_off" };
      return Response.json(checked(scoreSchema, scoreOff ? off : { ...structuredClone(score), scheme_id: ID, basis_scheme_id: ID }));
    }
    if (path.endsWith("/consent")) return Response.json(checked(fitConsentSchema, { document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted: false }));
    if (path.endsWith("/portfolio-fit")) return Response.json(checked(fitSchema, { status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" }));
    return Response.json(checked(reportUnavailableSchema, { status: "unavailable", reason: "not_computed_yet" }));
  }));
});
afterEach(() => { invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
function mount() {
  return renderInShell(<Routes><Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} /></Routes>, { path: `/explore/funds/${ID}` });
}

it("mounts the news card inside the News panel after pressing its tab", async () => {
  const view = mount();
  const tabs = await screen.findByTestId("ex-fund-tabs");
  fireEvent.click(within(tabs).getByRole("tab", { name: (n: string) => n === copy.tabs.news }));
  const card = await screen.findByTestId("ex-news-card");
  const panel = view.container.querySelector("#ex-fund-panel-news");
  expect(panel).toContainElement(card);
  expect(panel).toBeVisible();
});

it("mounts the score card inside Overview", async () => {
  const view = mount();
  const card = await screen.findByTestId("ex-score-card");
  expect(view.container.querySelector("#ex-fund-panel-overview")).toContainElement(card);
});

it("keeps Fund at a glance on Overview when the score is off", async () => {
  scoreOff = true;
  const view = mount();
  const glance = await screen.findByRole("heading", { name: (n: string) => n === copy.fund.glance });
  await waitFor(() => expect(vi.mocked(fetch).mock.calls.some(([url]) => new URL(String(url), "http://localhost").pathname.endsWith("/score"))).toBe(true));
  const panel = view.container.querySelector("#ex-fund-panel-overview");
  expect(panel).toContainElement(glance);
  expect(panel?.querySelector('[data-testid="ex-score-card"]')).toBeNull();
});
