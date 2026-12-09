import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";
import ready from "@/features/fund-scores/fixtures/fund_scores.json";
import hidden from "@/features/fund-scores/fixtures/fund_scores_hidden.json";
import type { FundScoresPayload, FundScoresUnavailable } from "@/features/fund-scores/types";
import { exploreScoreCardCopy } from "@/features/explore/exploreCopy";
import { FundScoresPage } from "./FundScoresPage";

afterEach(cleanup);
const data = ready as FundScoresPayload;
it("renders_table_rows_and_count_line", () => {
  render(<FundScoresPage data={{ ...data, rows: [...data.rows].reverse() }} />);
  expect(screen.getByRole("region", { name: "Fund scores" })).toBeInTheDocument();
  expect(screen.getByTestId("print-fund-scores-count")).toHaveTextContent("7 of 9 funds scored; 2 not scored yet");
  const table = screen.getByTestId("print-fund-scores-table");
  expect(within(table).getAllByRole("columnheader").map(el => el.textContent)).toEqual(["Fund", "Member", "Band", "Score", "Rank", "Change", "Flags"]);
  expect(screen.getAllByTestId(/^print-fund-scores-row-/).map(el => el.dataset.testid)).toEqual(data.rows.map(r => `print-fund-scores-row-${r.scheme_id}`));
  expect(screen.getByTestId(`print-fund-scores-score-${data.rows[0].scheme_id}`)).toHaveTextContent(/^85\.0$/);
  expect(screen.getByTestId(`print-fund-scores-rank-${data.rows[0].scheme_id}`)).toHaveTextContent(/^3 of 25$/);
  expect(screen.getByTestId(`print-fund-scores-change-${data.rows[0].scheme_id}`)).toHaveTextContent(/^\+1\.2$/);
  expect(within(table).getAllByText(exploreScoreCardCopy.notScored.out_of_scope)).toHaveLength(2);
  for (const cell of ["score", "rank", "change"]) expect(screen.getByTestId(`print-fund-scores-${cell}-${data.rows[7].scheme_id}`)).toHaveTextContent(/^—$/);
  expect(within(table).queryAllByRole("button")).toHaveLength(0);
  expect(screen.queryByText(/portfolio|total/i)).not.toBeInTheDocument();
});
it.each([null, undefined])("omitted_when_null_or_absent: %s", value => {
  expect(render(<FundScoresPage data={value} />).container).toBeEmptyDOMElement();
});
it("renders_nothing_when_unavailable", () => {
  expect(render(<FundScoresPage data={hidden as FundScoresUnavailable} />).container).toBeEmptyDOMElement();
});
it("shares_chip_flags_and_growth_note", () => {
  render(<FundScoresPage data={{ ...data, rows: data.rows.map((r, i) => i === 0 ? { ...r, idcw_growth_twin: true } : r) }} />);
  expect(within(screen.getByTestId(`print-fund-scores-band-${data.rows[0].scheme_id}`)).getByTestId("score-band-pill")).toHaveTextContent(data.rows[0].band as string);
  expect(screen.getByText(exploreScoreCardCopy.growthTwin)).toBeInTheDocument();
  for (const label of ["PROVISIONAL", "SMALL PEER GROUP", "DATA INCOMPLETE: PE"]) expect(screen.getByText(label)).toBeInTheDocument();
});
