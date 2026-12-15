import { fireEvent, screen } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "../individual-fund/fixtures/schema";
import notHeld from "../individual-fund/fixtures/summary_not_held.json";
import { exploreCopy as copy } from "./exploreCopy";
import overview from "./fixtures/overview.json";
import series from "./fixtures/calc_series.json";
import watchlistEmpty from "./fixtures/watchlist_empty.json";
import { calcSeriesSchema, fitConsentSchema, fitSchema, overviewSchema, reportUnavailableSchema, summarySchema, type HistoryStatus } from "./types";
import { resetCompareTrayForTests } from "./useCompareTray";
import { ExploreFundPage } from "./ExploreFundPage";

// Owner decision 15 Dec 2026: a fund with too little price history shows one line, never return or risk figures.
function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const summary = checked(summarySchema, notHeld);
const ID = summary.scheme.id;
const LINE = "This fund has only 37 days of price history, so long-period returns and risk numbers are not shown yet.";
let history: HistoryStatus | undefined;

beforeEach(() => {
  invalidateApiCache();
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockImplementation(async url => {
    const path = new URL(String(url), "http://localhost").pathname;
    if (path.endsWith("/summary")) return Response.json(summary);
    if (path.endsWith("/overview")) {
      const body: Record<string, unknown> = { ...structuredClone(overview), scheme_id: ID };
      if (history === undefined) delete body.history_status; else body.history_status = history;
      return Response.json(checked(overviewSchema, body));
    }
    if (path.endsWith("/calc-series")) return Response.json(checked(calcSeriesSchema, { ...structuredClone(series), scheme_id: ID }));
    if (path.endsWith("/consent")) return Response.json(checked(fitConsentSchema, { document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted: false }));
    if (path.endsWith("/portfolio-fit")) return Response.json(checked(fitSchema, { status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" }));
    if (path === "/explore/watchlist") return Response.json(watchlistEmpty);
    return Response.json(checked(reportUnavailableSchema, { status: "unavailable", reason: "not_computed_yet" }));
  }));
});
afterEach(() => {
  invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks();
  sessionStorage.clear(); resetCompareTrayForTests(); history = undefined;
});

function mount() {
  return renderInShell(
    <Routes><Route path={`/explore/funds/${ID}/*`} element={<ExploreFundPage />} /></Routes>,
    { path: `/explore/funds/${ID}` },
  );
}

function openTab(key: string) {
  fireEvent.click(document.getElementById(`ex-fund-tab-${key}`)!);
}

it("shows the line on Overview, Performance and Risk and draws no return or risk figures", async () => {
  history = { sufficient: false, nav_days: 37, since: "2026-10-25" };
  mount();
  expect(await screen.findByTestId("ex-short-history-overview")).toHaveTextContent(LINE);
  expect(screen.queryByTestId("ex-calc-tile")).toBeNull();
  openTab("performance");
  expect(screen.getByTestId("ex-short-history-performance")).toHaveTextContent(LINE);
  expect(screen.queryByTestId("ex-perf-returns")).toBeNull();
  openTab("risk");
  expect(screen.getByTestId("ex-short-history-risk")).toHaveTextContent(LINE);
  expect(screen.queryByTestId("ex-perf-returns")).toBeNull();
});

it.each([
  ["enough history", { sufficient: true, nav_days: 900, since: "2020-01-01" } as HistoryStatus],
  ["an older backend without the field", undefined],
])("keeps the page unchanged for %s", async (_label, status) => {
  history = status;
  mount();
  expect(await screen.findByTestId("ex-calc-tile")).toBeInTheDocument();
  expect(screen.queryByTestId("ex-short-history-overview")).toBeNull();
  openTab("performance");
  expect(screen.queryByTestId("ex-short-history-performance")).toBeNull();
  expect(await screen.findByTestId("ex-perf-returns")).toBeInTheDocument();
});
