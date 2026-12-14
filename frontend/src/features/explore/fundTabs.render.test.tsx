import { screen, within } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { invalidateApiCache } from "@/lib/apiClient";
import { exploreCopy as copy } from "./exploreCopy";
import type { SummaryResponse } from "./types";
import notHeld from "../individual-fund/fixtures/summary_not_held.json";
import overview from "./fixtures/overview.json";
import series from "./fixtures/calc_series.json";
import { ExploreFundPage } from "./ExploreFundPage";

vi.mock("./fundTabs", () => ({ fundTabs: [
  { key: "overview", label: "Overview", ready: true },
  { key: "portfolio", label: "Portfolio", ready: true },
  { key: "performance", label: "Performance", ready: true },
  { key: "risk", label: "Risk", ready: false },
  { key: "aum-flows", label: "AUM & Flows", ready: true },
  { key: "fund-manager", label: "Fund Manager", ready: true },
  { key: "expenses", label: "Expenses", ready: true },
  { key: "news", label: "News", ready: false },
  { key: "scheme-details", label: "Scheme Details", ready: true },
] }));

let summary: SummaryResponse;
beforeEach(() => {
  invalidateApiCache(); summary = notHeld as SummaryResponse;
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockImplementation(async url => {
    const path = new URL(String(url), "http://localhost").pathname;
    if (path.endsWith("/summary")) return Response.json(summary);
    if (path.endsWith("/overview")) return Response.json({ ...overview, scheme_id: summary.scheme.id });
    if (path.endsWith("/calc-series")) return Response.json({ ...series, scheme_id: summary.scheme.id });
    if (path.endsWith("/consent")) return Response.json({ document_type: "explore_portfolio_fit", document_version: "1", content: copy.consentDescription, accepted: false });
    if (path.endsWith("/portfolio-fit")) return Response.json({ status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" });
    return Response.json({ status: "unavailable", reason: "not_computed_yet" });
  }));
});
afterEach(() => { invalidateApiCache(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
function mount() {
  renderInShell(<Routes><Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} /></Routes>, { path: `/explore/funds/${summary.scheme.id}` });
}
it("omits explicitly unready Risk and News while rendering Overview", async () => {
  mount();
  const strip = await screen.findByTestId("ex-fund-tabs");
  const names = within(strip).getAllByRole("tab").map(tab => tab.textContent);
  expect(names).toContain("Overview");
  expect(names).not.toContain("Risk");
  expect(names).not.toContain("News");
});
