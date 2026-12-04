import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { APPROXIMATE_COPY } from "@/lib/approximateCopy";
import { renderInShell } from "@/shell/testing";
import { fixture } from "../fixtures";
import type { ScoreResponse, SummaryResponse } from "../types";
import type { FundSection } from "../useFundSection";
import { InvestmentDetails } from "./InvestmentDetails";
import { StatBand } from "./StatBand";

vi.mock("../api", () => ({ fundPageApi: { folioNumber: vi.fn() } }));

type Lot = NonNullable<SummaryResponse["details"]["opening_lot"]>;

function withLot(lot: Lot | null): SummaryResponse {
  const base = fixture<SummaryResponse>("summary_family");
  return { ...base, details: { ...base.details, opening_lot: lot } };
}

const score: FundSection<ScoreResponse> = {
  status: "ready", data: fixture<ScoreResponse>("score_stored"), reason: null, error: null, retry: vi.fn(),
};

const lot = (cost_source: Lot["cost_source"]): Lot => ({ units: "10.000", since: "2020-01-01", cost_source });

describe("approximate label on the individual fund page (debt P5 Task 10, A1)", () => {
  it("shows the note under invested when the opening lot cost came from the statement", () => {
    renderInShell(<InvestmentDetails summary={withLot(lot("cas_cost"))} />, { scope: {} });
    expect(screen.getByTestId("approx-note")).toHaveTextContent(APPROXIMATE_COPY.note);
    expect(screen.queryByTestId("approx-badge")).toBeNull();
  });

  it("shows the badge instead when the cost was estimated from the NAV on the start date", () => {
    renderInShell(<InvestmentDetails summary={withLot(lot("nav_on_start"))} />, { scope: {} });
    expect(screen.getByTestId("approx-badge")).toHaveTextContent(APPROXIMATE_COPY.badge);
    expect(screen.queryByTestId("approx-note")).toBeNull();
  });

  it("shows nothing when there is no opening lot", () => {
    renderInShell(<InvestmentDetails summary={withLot(null)} />, { scope: {} });
    expect(screen.queryByTestId("approx-note")).toBeNull();
    expect(screen.queryByTestId("approx-badge")).toBeNull();
  });

  it("stat band follows the same rule", () => {
    const { unmount } = renderInShell(<StatBand summary={withLot(lot("manual"))} score={score} />, { scope: {} });
    expect(screen.getByTestId("approx-note")).toHaveTextContent(APPROXIMATE_COPY.note);
    unmount();
    renderInShell(<StatBand summary={withLot(null)} score={score} />, { scope: {} });
    expect(screen.queryByTestId("approx-note")).toBeNull();
  });
});
