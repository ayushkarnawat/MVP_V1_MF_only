import { cleanup, screen, within } from "@testing-library/react";
import { Route, Routes } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import { invalidateApiCache } from "@/lib/apiClient";
import { PERMANENT_REASONS, type ContractAScoreCard, type NotScoredReason } from "@/types/qaFixes";
import contractScoreCard from "../../../../../Docs/orchestration/qa-fixes-fixtures/contract-a-score-card.json";
import contractNotScoredIndex from "../../../../../Docs/orchestration/qa-fixes-fixtures/contract-a-not-scored-index.json";
import notHeldSummary from "../../individual-fund/fixtures/summary_not_held.json";
import heldSummary from "../fixtures/summary_held.json";
import overviewFixture from "../fixtures/overview.json";
import calcSeriesFixture from "../fixtures/calc_series.json";
import * as api from "../api";
import { exploreScoreCardCopy as copy } from "../exploreCopy";
import { ExploreFundPage } from "../ExploreFundPage";
import { ScoreCard } from "./ScoreCard";

const scoreCardFixture = contractScoreCard as ContractAScoreCard;
const notScoredIndexFixture = contractNotScoredIndex as ContractAScoreCard;

afterEach(() => {
  cleanup();
  invalidateApiCache();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function renderContractCard(payload: ContractAScoreCard | { status: "unavailable"; reason: "score_off" }) {
  vi.spyOn(api, "getFundScore").mockResolvedValue(payload as never);
  const view = renderInShell(<ScoreCard schemeId={String(scoreCardFixture.scheme_id)} />);
  if ("score" in payload && payload.score !== null) {
    await screen.findByTestId("ex-score-card");
  }
  return view;
}

function stubFundPageFetch(scorePayload: ContractAScoreCard, summary = heldSummary) {
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>().mockImplementation(async (url) => {
      const path = new URL(String(url), "http://localhost").pathname;
      if (path.endsWith("/summary")) return Response.json(summary);
      if (path.endsWith("/overview")) return Response.json({ ...overviewFixture, scheme_id: summary.scheme.id });
      if (path.endsWith("/calc-series")) return Response.json({ ...calcSeriesFixture, scheme_id: summary.scheme.id });
      if (path.endsWith("/score")) return Response.json(scorePayload);
      if (path.endsWith("/portfolio-fit")) {
        return Response.json({ status: "unavailable", reason: "consent_required", as_of: null, computed_at: "2026-11-30T12:00:00Z" });
      }
      return Response.json({ status: "unavailable", reason: "not_computed_yet" });
    }),
  );
}

it("rank_line_says_direct_plans_for_direct", async () => {
  await renderContractCard(scoreCardFixture);
  expect(screen.getByTestId("ex-score-rank")).toHaveTextContent("Rank 3 of 23 · Flexi Cap, Direct plans");
});

it("cost_part_shows_not_available_chip_and_half_bar", async () => {
  await renderContractCard(scoreCardFixture);
  const rows = screen.getAllByTestId("ex-score-bar");
  const costRow = rows.find((row) => row.getAttribute("data-key") === "cost")!;
  expect(costRow).toHaveAttribute("data-neutral", "true");
  expect(within(costRow).getByTestId("ex-score-bar-value")).toHaveTextContent(copy.barNotAvailable);
  const meter = within(costRow).getByRole("meter", { name: "Cost" });
  expect(meter).toHaveAttribute("aria-valuenow", "50");
});

it("seven_parts_with_weights_and_values", async () => {
  await renderContractCard(scoreCardFixture);
  const rows = screen.getAllByTestId("ex-score-bar");
  expect(rows).toHaveLength(7);
  for (const [index, part] of scoreCardFixture.parts.entries()) {
    expect(within(rows[index]).getByText(part.label)).toBeInTheDocument();
    expect(within(rows[index]).getByTestId("ex-score-bar-weight")).toHaveTextContent(`${part.weight_pct}%`);
    if (part.available && part.value !== null) {
      expect(within(rows[index]).getByTestId("ex-score-bar-value")).toHaveTextContent(String(part.value));
    }
  }
});

it("band_scale_line_and_disclaimer_present", async () => {
  await renderContractCard(scoreCardFixture);
  expect(screen.getByTestId("qf-sc-band-scale")).toHaveTextContent(copy.bandScale);
  expect(screen.getByTestId("qf-sc-disclaimer")).toHaveTextContent(copy.disclaimer);
  expect(screen.getByTestId("ex-score-method-link")).toHaveTextContent(copy.methodLink);
});

it("renders_nothing_when_flag_off", async () => {
  const view = renderInShell(<ScoreCard schemeId="101" prefetched={{ status: "unavailable", reason: "score_off" }} />);
  expect(view.container).toBeEmptyDOMElement();
  expect(screen.queryByTestId("ex-score-card")).toBeNull();
});

it.each(PERMANENT_REASONS)("permanent_reason_renders_one_chip_and_no_card: %s", async (reason) => {
  const payload: ContractAScoreCard = {
    ...notScoredIndexFixture,
    not_scored_reason: reason,
  };
  stubFundPageFetch(payload, notHeldSummary as typeof heldSummary);
  renderInShell(
    <Routes>
      <Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} />
    </Routes>,
    { path: `/explore/funds/${notHeldSummary.scheme.id}` },
  );
  const chip = await screen.findByTestId("qf-sc-not-scored-chip");
  expect(chip).toHaveTextContent(copy.notScoredPermanent[reason]);
  expect(screen.queryByTestId("ex-score-card")).toBeNull();
});

it.each(["history_under_3_years", "small_group", "plan_unknown", "data_missing"] as NotScoredReason[])(
  "temporary_reason_renders_slim_card: %s",
  async (reason) => {
    const payload: ContractAScoreCard = {
      ...notScoredIndexFixture,
      not_scored_reason: reason,
    };
    vi.spyOn(api, "getFundScore").mockResolvedValue(payload as never);
    renderInShell(<ScoreCard schemeId="202" />);
    const card = await screen.findByTestId("ex-score-card");
    expect(within(card).getByTestId("ex-score-note")).toHaveTextContent(
      copy.notScoredTemporary[reason as keyof typeof copy.notScoredTemporary],
    );
    expect(within(card).queryAllByTestId("ex-score-bar")).toHaveLength(0);
  },
);

it("stat_band_is_full_width_without_score_card", async () => {
  stubFundPageFetch(notScoredIndexFixture, heldSummary);
  renderInShell(
    <Routes>
      <Route path="/explore/funds/:schemeId/*" element={<ExploreFundPage />} />
    </Routes>,
    { path: `/explore/funds/${heldSummary.scheme.id}` },
  );
  await screen.findByTestId("qf-sc-not-scored-chip");
  const tile = await screen.findByTestId("tile-value-figure");
  expect(tile).toBeInTheDocument();
  expect(screen.queryByTestId("ex-score-card")).toBeNull();
  const twoCol = screen.getByTestId("ex-ov-two");
  expect(twoCol.compareDocumentPosition(tile) & Node.DOCUMENT_POSITION_PRECEDING).toBeTruthy();
});

it("no_empty_score_rows_for_unscored_fund", async () => {
  const payload: ContractAScoreCard = {
    ...notScoredIndexFixture,
    not_scored_reason: "history_under_3_years",
  };
  vi.spyOn(api, "getFundScore").mockResolvedValue(payload as never);
  renderInShell(<ScoreCard schemeId="202" />);
  await screen.findByTestId("ex-score-card");
  expect(screen.queryAllByTestId("ex-score-bar")).toHaveLength(0);
  expect(screen.queryAllByTestId("ex-score-bar-value")).toHaveLength(0);
});
