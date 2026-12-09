import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import ready from "@/features/fund-scores/fixtures/fund_scores.json";
import hidden from "@/features/fund-scores/fixtures/fund_scores_hidden.json";
import longNames from "@/features/fund-scores/fixtures/fund_scores_long_names.json";
import type { FundScoresPayload, FundScoresUnavailable } from "@/features/fund-scores/types";
import { exploreScoreCardCopy } from "@/features/explore/exploreCopy";
import { MobileFundScores } from "./MobileFundScores";

afterEach(cleanup);
const data = ready as FundScoresPayload;
it("renders_count_line", () => {
  render(<MobileFundScores data={data} onOpenFund={vi.fn()} />);
  expect(screen.getByRole("heading", { name: "Your funds’ scores" })).toBeInTheDocument();
  expect(screen.getByTestId("mobile-fund-scores-count")).toHaveTextContent("7 of 9 funds scored; 2 not scored yet");
  expect(screen.getByRole("list")).toBe(screen.getByTestId("mobile-fund-scores-list"));
  expect(screen.queryByText(/portfolio|total/i)).not.toBeInTheDocument();
});
it("sorts_by_score_desc_unscored_last", () => {
  render(<MobileFundScores data={{ ...data, rows: [...data.rows].reverse() }} onOpenFund={vi.fn()} />);
  expect(screen.getAllByTestId(/^mobile-fund-scores-row-/).map(el => el.dataset.testid)).toEqual(data.rows.map(r => `mobile-fund-scores-row-${r.scheme_id}`));
  const first = screen.getByTestId(`mobile-fund-scores-row-${data.rows[0].scheme_id}`);
  expect(within(first).getByTestId("score-band-pill")).toBeInTheDocument();
  expect(within(first).getByText("Excellent")).toBeInTheDocument();
  expect(screen.getByTestId(`mobile-fund-scores-score-${data.rows[0].scheme_id}`)).toHaveTextContent(/^85\.0$/);
  expect(screen.getByTestId(`mobile-fund-scores-rank-${data.rows[0].scheme_id}`)).toHaveTextContent(/^Rank 3 of 25$/);
});
it("not_scored_row_shows_reason_without_chip", () => {
  render(<MobileFundScores data={data} onOpenFund={vi.fn()} />);
  for (const index of [7, 8]) {
    const row = screen.getByTestId(`mobile-fund-scores-row-${data.rows[index].scheme_id}`);
    expect(within(row).getByText(exploreScoreCardCopy.notScored.out_of_scope)).toBeInTheDocument();
    expect(within(row).queryByTestId("score-band-pill")).not.toBeInTheDocument();
  }
});
it("tap_opens_fund_page", () => {
  const open = vi.fn(); render(<MobileFundScores data={data} onOpenFund={open} />);
  fireEvent.click(screen.getByTestId(`mobile-fund-scores-row-${data.rows[0].scheme_id}`));
  expect(open).toHaveBeenLastCalledWith(data.rows[0].scheme_id);
  open.mockClear(); fireEvent.click(screen.getByRole("button", { name: data.rows[1].fund_name }));
  expect(open).toHaveBeenCalledExactlyOnceWith(data.rows[1].scheme_id);
});
it("renders_nothing_when_unavailable", () => {
  expect(render(<MobileFundScores data={hidden as FundScoresUnavailable} onOpenFund={vi.fn()} />).container).toBeEmptyDOMElement();
});
it("long_name_has_full_title", () => {
  render(<MobileFundScores data={longNames as FundScoresPayload} onOpenFund={vi.fn()} />);
  expect(screen.getByTestId(`mobile-fund-scores-name-${longNames.rows[0].scheme_id}`)).toHaveAttribute("title", longNames.rows[0].fund_name);
});
