import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { renderInShell } from "@/shell/testing";
import readyScores from "@/features/fund-scores/fixtures/fund_scores.json";
import type { FundScoresPayload } from "@/features/fund-scores/types";
import { exploreScoreCardCopy } from "@/features/explore/exploreCopy";
import * as exploreApi from "@/features/explore/api";
import scoreGolden from "@/features/explore/fixtures/score.json";
import type { FundScore } from "@/features/explore/types";
import { ScoreCard } from "@/features/explore/components/ScoreCard";
import { FundScoresGroup } from "@/features/mutual-funds/other/FundScoresGroup";
import { MobileFundScores } from "@/mobile/features/analytics/MobileFundScores";
import { FundScoresPage } from "@/print/FundScoresPage";
import { ScoreDisclaimer } from "./ScoreDisclaimer";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

it("renders_the_methodology_sentence", () => {
  render(<ScoreDisclaimer />);
  const el = screen.getByTestId("qf-sc-disclaimer");
  expect(el).toHaveTextContent(exploreScoreCardCopy.disclaimer);
});

it("appears_on_card_table_mobile_list_and_pdf_page", async () => {
  const scoresData = readyScores as FundScoresPayload;

  vi.spyOn(exploreApi, "getFundScore").mockResolvedValue(scoreGolden as FundScore);
  const cardView = renderInShell(<ScoreCard schemeId={scoreGolden.scheme_id} />);
  expect(await screen.findByTestId("qf-sc-disclaimer")).toHaveTextContent(exploreScoreCardCopy.disclaimer);
  cardView.unmount();

  const tableView = render(<FundScoresGroup data={scoresData} onOpenFund={vi.fn()} />);
  expect(screen.getByTestId("qf-sc-disclaimer")).toHaveTextContent(exploreScoreCardCopy.disclaimer);
  tableView.unmount();

  const mobileView = render(<MobileFundScores data={scoresData} onOpenFund={vi.fn()} />);
  expect(screen.getByTestId("qf-sc-disclaimer")).toHaveTextContent(exploreScoreCardCopy.disclaimer);
  mobileView.unmount();

  const pdfView = render(<FundScoresPage data={scoresData} />);
  expect(screen.getByTestId("qf-sc-disclaimer")).toHaveTextContent(exploreScoreCardCopy.disclaimer);
  pdfView.unmount();
});
