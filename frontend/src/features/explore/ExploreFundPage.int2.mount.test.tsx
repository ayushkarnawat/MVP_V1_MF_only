import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { Route, Routes, useParams } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { invalidateApiCache } from "@/lib/apiClient";
import { renderInShell } from "@/shell/testing";
import type { Schema } from "../individual-fund/fixtures/schema";
import notHeld from "../individual-fund/fixtures/summary_not_held.json";
import * as api from "./api";
import { exploreCompareCopy, exploreCopy as copy, exploreOverviewExtrasCopy, exploreWatchlistCopy } from "./exploreCopy";
import categoryFunds from "./fixtures/category_funds_flexi.json";
import compareGolden from "./fixtures/compare.json";
import overview from "./fixtures/overview.json";
import series from "./fixtures/calc_series.json";
import schemeDetails from "./fixtures/scheme_details.json";
import variantsFour from "./fixtures/variants_four.json";
import watchlistEmpty from "./fixtures/watchlist_empty.json";
import { calcSeriesSchema, fitConsentSchema, fitSchema, overviewSchema, reportUnavailableSchema, summarySchema } from "./types";
import type { CompareResult, SummaryResponse } from "./types";
import { COMPARE_TRAY_STORAGE_KEY, resetCompareTrayForTests } from "./useCompareTray";
import { ExploreFundPage } from "./ExploreFundPage";

function checked<T>(schema: Schema<T>, value: unknown): T {
  const errors = schema.check(value, "$");
  if (errors.length) throw new Error(errors.join("\n"));
  return value as T;
}
const baseSummary = checked(summarySchema, notHeld);
const ID = baseSummary.scheme.id;
let summary: SummaryResponse;
let extra: (path: string) => Response | null;

beforeEach(() => {
  invalidateApiCache();
  summary = structuredClone(baseSummary);
  extra = () => null;
  vi.spyOn(api, "getCompare").mockResolvedValue(compareGolden as CompareResult);
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockImplementation(async url => {
    const path = new URL(String(url), "http://localhost").pathname;
    const own = extra(path);
    if (own) return own;
    if (path.endsWith("/summary")) return Response.json(summary);
    if (path.endsWith("/overview")) return Response.json(checked(overviewSchema, { ...structuredClone(overview), scheme_id: ID }));
    if (path.endsWith("/calc-series")) return Response.json(checked(calcSeriesSchema, { ...structuredClone(series), scheme_id: ID }));
    if (path.endsWith("/consent")) return Response.json(checked(fitConsentSchema, { document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted: false }));
    if (path.endsWith("/portfolio-fit")) return Response.json(checked(fitSchema, { status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" }));
    if (path === "/explore/watchlist") return Response.json(watchlistEmpty);
    return Response.json(checked(reportUnavailableSchema, { status: "unavailable", reason: "not_computed_yet" }));
  }));
});
afterEach(() => {
  invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks();
  sessionStorage.clear(); resetCompareTrayForTests();
});
function seedTray(ids: string[]) {
  sessionStorage.setItem(COMPARE_TRAY_STORAGE_KEY, JSON.stringify(ids));
  resetCompareTrayForTests({ rereadStorage: true });
}
function OtherFund() {
  const { schemeId } = useParams();
  return <div data-testid="other-fund">{schemeId}</div>;
}
function mount() {
  return renderInShell(
    <Routes>
      <Route path={`/explore/funds/${ID}/*`} element={<ExploreFundPage />} />
      <Route path="/explore/funds/:schemeId/*" element={<OtherFund />} />
    </Routes>,
    { path: `/explore/funds/${ID}` },
  );
}

it("X3-12: mounts the compare toggle in the fund header and the tray strip on the page", async () => {
  mount();
  const header = await screen.findByTestId("ex-fund-header");
  const toggle = within(header).getByTestId("ex-compare-toggle");
  expect(toggle).toHaveAccessibleName(`${exploreCompareCopy.toggleAdd}, ${summary.scheme.name}`);
  expect(screen.queryByTestId("ex-compare-tray")).toBeNull();
  fireEvent.click(toggle);
  const tray = await screen.findByTestId("ex-compare-tray");
  expect(screen.getByTestId("ex-fund-page")).toContainElement(tray);
  expect(within(header).getByTestId("ex-compare-toggle")).toHaveAttribute("aria-pressed", "true");
});

it("X3-12: shows a seeded tray above the fund header", async () => {
  seedTray(compareGolden.rows.map(row => row.scheme_id).slice(0, 2));
  mount();
  const header = await screen.findByTestId("ex-fund-header");
  const tray = screen.getByTestId("ex-compare-tray");
  expect(tray.compareDocumentPosition(header) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  await waitFor(() => expect(within(tray).getAllByTestId("ex-compare-tray-chip")).toHaveLength(2));
});

it("X2-22: mounts the watchlist star in the fund header", async () => {
  mount();
  const header = await screen.findByTestId("ex-fund-header");
  const star = within(header).getByTestId("ex-watch-star");
  await waitFor(() => expect(star).toHaveTextContent(exploreWatchlistCopy.add));
  expect(star).toHaveAttribute("aria-pressed", "false");
});

it("X1-20: mounts the variant switch under the fund header and opens the chosen sibling", async () => {
  const directGrowth = "00000000-0000-0000-0000-0000000000a1";
  const regularGrowth = "00000000-0000-0000-0000-0000000000a2";
  summary.variants = (variantsFour as NonNullable<SummaryResponse["variants"]>)
    .map(v => (v.scheme_id === directGrowth ? { ...v, scheme_id: ID } : v));
  mount();
  const header = await screen.findByTestId("ex-fund-header");
  const card = await screen.findByTestId("ex-variant-switch");
  expect(header.compareDocumentPosition(card) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  const plan = within(card).getByTestId("ex-variant-plan");
  fireEvent.click(within(plan).getByRole("radio", { name: copy.variant.regular }));
  expect(await screen.findByTestId("other-fund")).toHaveTextContent(regularGrowth);
});

it("X1-20: draws no variant switch when the summary lists no variants", async () => {
  summary.variants = [];
  mount();
  await screen.findByTestId("ex-fund-header");
  expect(screen.queryByTestId("ex-variant-switch")).toBeNull();
});

it("X4-16: puts In simple words on the Overview from the category explainer and the scheme objective", async () => {
  const invests = categoryFunds.explainer.invests;
  const objective = schemeDetails.facts.objective.value;
  const categoryPath = `/explore/categories/${encodeURIComponent(summary.scheme.category)}/funds`;
  extra = path => {
    if (path.endsWith("/scheme-details")) return Response.json({ ...structuredClone(schemeDetails), scheme_id: ID });
    if (path === categoryPath) return Response.json(categoryFunds);
    return null;
  };
  const view = mount();
  const block = await screen.findByTestId("ex-ov-simple");
  expect(view.container.querySelector("#ex-fund-panel-overview")).toContainElement(block);
  await waitFor(() => expect(block).toHaveTextContent(invests));
  await waitFor(() => expect(block).toHaveTextContent(exploreOverviewExtrasCopy.objectiveLine.replace("{objective}", objective)));
});

it("X4-16: draws no In simple words block when neither source has a sentence", async () => {
  const view = mount();
  await screen.findByTestId("ex-fund-facts");
  await waitFor(() => expect(vi.mocked(fetch).mock.calls.some(([url]) => String(url).includes("/scheme-details"))).toBe(true));
  expect(view.container.querySelector('[data-testid="ex-ov-simple"]')).toBeNull();
});
