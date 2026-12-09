import { expect, it } from "vitest";
import fixture from "./fixtures/fund_scores.json";
import { exploreScoreCardCopy } from "../explore/exploreCopy";
import { changeText, countLine, flagChips, fundScoresColumns, fundScoresCopy, mobileRankText, notScoredLine, rankText } from "./fundScoresLogic";

it("formats the backend counts without calculating a portfolio score", () => {
  expect(countLine(fixture.counts)).toBe("7 of 9 funds scored; 2 not scored yet");
  expect(countLine({ scored: 0, total: 0, not_scored: 0 })).toBe("0 of 0 funds scored; 0 not scored yet");
  expect(fundScoresCopy).toEqual({ groupTitle: "Fund scores", mobileHeading: "Your funds’ scores" });
});
it("formats ranks only when both rank and peer count exist", () => {
  expect(rankText(fixture.rows[0])).toBe("3 of 25");
  expect(rankText(fixture.rows[1])).toBe("—");
  expect(rankText({ ...fixture.rows[0], peer_count: null })).toBe("—");
  expect(mobileRankText(fixture.rows[0])).toBe("Rank 3 of 25");
  expect(mobileRankText(fixture.rows[1])).toBe("—");
  expect(fundScoresColumns).toEqual(["Fund", "Member", "Band", "Score", "Rank", "Change", "Flags"]);
});
it("preserves signed backend decimals and uses the true minus sign", () => {
  expect(changeText(fixture.rows[0])).toBe("+1.2");
  expect(changeText({ ...fixture.rows[0], change: "-0.8" })).toBe("−0.8");
  expect(changeText({ ...fixture.rows[0], change: "+0.0" })).toBe("+0.0");
  expect(changeText(fixture.rows[1])).toBe("—");
});
it("reuses every approved not-scored reason by backend text key", () => {
  for (const [key, text] of Object.entries(exploreScoreCardCopy.notScored)) {
    expect(notScoredLine(`not_scored.${key}`)).toBe(text);
  }
  expect(notScoredLine(fixture.rows[7].text_key)).toBe(exploreScoreCardCopy.notScored.out_of_scope);
  expect(notScoredLine(null)).toBe(exploreScoreCardCopy.notScored.no_published_score);
  expect(notScoredLine("not_scored.future_reason")).toBe(exploreScoreCardCopy.notScored.no_published_score);
});
it("formats flags with the approved chips and metric short names", () => {
  expect(flagChips(fixture.rows[0])).toEqual([]);
  expect(flagChips(fixture.rows[1])).toEqual(["PROVISIONAL"]);
  expect(flagChips(fixture.rows[2])).toEqual(["SMALL PEER GROUP"]);
  expect(flagChips(fixture.rows[3])).toEqual(["DATA INCOMPLETE: PE"]);
  expect(flagChips({ flags: ["data_incomplete:ir", "DATA_INCOMPLETE:pe", "data_incomplete:median", "data_incomplete:hit", "data_incomplete:capture", "data_incomplete:sortino", "data_incomplete:ter", "held", "unknown"] })).toEqual([
    "DATA INCOMPLETE: IR", "DATA INCOMPLETE: PE", "DATA INCOMPLETE: Median", "DATA INCOMPLETE: Hit", "DATA INCOMPLETE: Capture", "DATA INCOMPLETE: Sortino", "DATA INCOMPLETE: TER",
  ]);
});
