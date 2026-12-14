import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import ready from "@/features/fund-scores/fixtures/fund_scores.json";
import hidden from "@/features/fund-scores/fixtures/fund_scores_hidden.json";
import longNames from "@/features/fund-scores/fixtures/fund_scores_long_names.json";
import type { FundScoresPayload, FundScoresUnavailable } from "@/features/fund-scores/types";
import { exploreScoreCardCopy } from "@/features/explore/exploreCopy";
import { FundScoresGroup } from "./FundScoresGroup";

afterEach(cleanup);
const data = ready as FundScoresPayload;
const row = (index: number) => screen.getByTestId(`fund-scores-row-${data.rows[index].scheme_id}`);
it("renders_count_line_7_of_9_with_2_not_scored_yet", () => {
  render(<FundScoresGroup data={data} onOpenFund={vi.fn()} />);
  expect(screen.getByRole("region", { name: "Fund scores" })).toBeInTheDocument();
  expect(screen.getByTestId("fund-scores-count")).toHaveTextContent("7 of 9 funds scored; 2 not scored yet");
  expect(within(screen.getByTestId("fund-scores-table")).getAllByRole("columnheader").map(el => el.textContent)).toEqual(["Fund", "Member", "Band", "Score", "Rank", "Change", "Flags"]);
  expect(screen.getByTestId(`fund-scores-score-${data.rows[0].scheme_id}`)).toHaveTextContent(/^85\.0$/);
  expect(screen.getByTestId(`fund-scores-rank-${data.rows[0].scheme_id}`)).toHaveTextContent(/^3 of 25$/);
  expect(screen.getByTestId(`fund-scores-change-${data.rows[0].scheme_id}`)).toHaveTextContent(/^\+1\.2$/);
  expect(within(row(0)).getByText(data.rows[0].member)).toBeInTheDocument();
});
it("sorts_by_score_desc_unscored_last", () => {
  render(<FundScoresGroup data={{ ...data, rows: [...data.rows].reverse() }} onOpenFund={vi.fn()} />);
  expect(screen.getAllByTestId(/^fund-scores-row-/).map(el => el.dataset.testid)).toEqual(data.rows.map(r => `fund-scores-row-${r.scheme_id}`));
});
it("not_scored_row_shows_reason_and_dashes", () => {
  render(<FundScoresGroup data={data} onOpenFund={vi.fn()} />);
  for (const index of [7, 8]) {
    expect(within(row(index)).getByText(exploreScoreCardCopy.notScored.out_of_scope)).toBeInTheDocument();
    for (const cell of ["score", "rank", "change"]) expect(screen.getByTestId(`fund-scores-${cell}-${data.rows[index].scheme_id}`)).toHaveTextContent(/^—$/);
    expect(within(row(index)).queryByTestId("score-band-pill")).not.toBeInTheDocument();
  }
});
it("row_click_opens_fund_page", () => {
  const open = vi.fn(); render(<FundScoresGroup data={data} onOpenFund={open} />);
  fireEvent.click(row(0)); expect(open).toHaveBeenLastCalledWith(data.rows[0].scheme_id);
  open.mockClear(); fireEvent.click(within(row(1)).getByRole("button", { name: data.rows[1].fund_name }));
  expect(open).toHaveBeenCalledExactlyOnceWith(data.rows[1].scheme_id);
});
it("idcw_row_shows_growth_note", () => {
  render(<FundScoresGroup data={{ ...data, rows: [{ ...data.rows[0], idcw_growth_twin: true }] }} onOpenFund={vi.fn()} />);
  expect(within(row(0)).getByText(exploreScoreCardCopy.growthTwin)).toBeInTheDocument();
});
it("renders_nothing_when_unavailable", () => {
  expect(render(<FundScoresGroup data={hidden as FundScoresUnavailable} onOpenFund={vi.fn()} />).container).toBeEmptyDOMElement();
});
it("no_total_or_portfolio_row", () => {
  const { container } = render(<FundScoresGroup data={data} onOpenFund={vi.fn()} />);
  expect(screen.getAllByTestId(/^fund-scores-row-/)).toHaveLength(9);
  expect(screen.queryByText(/portfolio|total/i)).not.toBeInTheDocument();
  expect(container.querySelector("tfoot")).toBeNull();
});
it("reuses_score_chip_and_renders_flags_and_true_minus", () => {
  render(<FundScoresGroup data={{ ...data, rows: data.rows.map((r, i) => i === 0 ? { ...r, change: "-0.8" } : r) }} onOpenFund={vi.fn()} />);
  expect(within(screen.getByTestId(`fund-scores-band-${data.rows[0].scheme_id}`)).getByTestId("score-band-pill")).toHaveTextContent(data.rows[0].band as string);
  expect(within(row(0)).getByText("Excellent")).toBeInTheDocument();
  expect(screen.getByTestId(`fund-scores-change-${data.rows[0].scheme_id}`)).toHaveTextContent(/^−0\.8$/);
  for (const [index, label] of [[1, "PROVISIONAL"], [2, "SMALL PEER GROUP"], [3, "DATA INCOMPLETE: PE"]] as const) expect(within(row(index)).getByText(label)).toBeInTheDocument();
});
it("unknown_plan_uses_approved_reason", () => {
  render(<FundScoresGroup data={{ ...data, rows: [{ ...data.rows[7], text_key: "not_scored.plan_unknown" }] }} onOpenFund={vi.fn()} />);
  expect(screen.getByText(exploreScoreCardCopy.notScored.plan_unknown)).toBeInTheDocument();
});
it("long_name_has_full_title", () => {
  render(<FundScoresGroup data={longNames as FundScoresPayload} onOpenFund={vi.fn()} />);
  expect(screen.getByTestId(`fund-scores-name-${longNames.rows[0].scheme_id}`)).toHaveAttribute("title", longNames.rows[0].fund_name);
});
