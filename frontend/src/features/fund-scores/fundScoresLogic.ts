import { exploreScoreCardCopy } from "../explore/exploreCopy";
import type { FundScoreRow, FundScoresCounts } from "./types";

export const fundScoresCopy = { groupTitle: "Fund scores", mobileHeading: "Your funds’ scores" } as const;
// Owner-approved 17 Dec 2026 (round 2): plain flags and not-ranked labels.
export const fundScoresFlagCopy = {
  terMissing: "Expense ratio missing for now",
  peMissing: "P/E missing for now",
} as const;
export const fundScoresRankCopy = {
  notRankedYet: "Not ranked yet",
  notRankedTooltips: {
    provisional: "Needs more history",
    small_group: "Too few funds in its group",
    data_gap: "Data missing",
  } as Record<string, string>,
} as const;
// Structural labels and chips specified in SF-3, shared by the print table.
export const fundScoresColumns = ["Fund", "Member", "Band", "Score", "Rank", "Change", "Flags"] as const;
const metricNames: Record<string, string> = { ir: "IR", pe: "PE", median: "Median", hit: "Hit", capture: "Capture", sortino: "Sortino", ter: "TER" };

export function countLine(counts: FundScoresCounts): string {
  return `${counts.scored} of ${counts.total} funds scored; ${counts.not_scored} not scored yet`;
}
export function rankText(row: Pick<FundScoreRow, "rank" | "peer_count" | "not_ranked_reason">): string {
  if (row.rank !== null && row.peer_count !== null) {
    return `${row.rank} of ${row.peer_count}`;
  }
  if (row.rank === null && row.not_ranked_reason) {
    return fundScoresRankCopy.notRankedYet;
  }
  return "—";
}
export function notRankedTooltip(row: Pick<FundScoreRow, "rank" | "not_ranked_reason">): string | undefined {
  if (row.rank !== null || !row.not_ranked_reason) return undefined;
  return fundScoresRankCopy.notRankedTooltips[row.not_ranked_reason];
}
export function mobileRankText(row: Pick<FundScoreRow, "rank" | "peer_count" | "not_ranked_reason">): string {
  const rank = rankText(row);
  return rank === "—" || rank === fundScoresRankCopy.notRankedYet ? rank : `${fundScoresColumns[4]} ${rank}`;
}
export function changeText(row: Pick<FundScoreRow, "change">): string {
  return row.change === null ? "—" : row.change.replace(/^-/, "−");
}
export function notScoredLine(textKey: string | null): string {
  const key = textKey?.replace(/^not_scored\./, "");
  const reasons = exploreScoreCardCopy.notScored;
  return key && Object.hasOwn(reasons, key) ? reasons[key as keyof typeof reasons] : reasons.no_published_score;
}
export function flagChips(row: Pick<FundScoreRow, "flags">): string[] {
  return row.flags.flatMap(flag => {
    const key = flag.toLowerCase();
    if (key === "small_peer_group") return ["SMALL PEER GROUP"];
    if (key === "provisional") return ["PROVISIONAL"];
    if (key === "data_incomplete:ter") return [fundScoresFlagCopy.terMissing];
    if (key === "data_incomplete:pe") return [fundScoresFlagCopy.peMissing];
    const metric = key.startsWith("data_incomplete:") ? metricNames[key.slice("data_incomplete:".length)] : undefined;
    return metric ? [`DATA INCOMPLETE: ${metric}`] : [];
  });
}
