import { exploreScoreCardCopy } from "../explore/exploreCopy";
import type { FundScoreRow, FundScoresCounts } from "./types";

export const fundScoresCopy = { groupTitle: "Fund scores", mobileHeading: "Your funds’ scores" } as const;
// Structural labels and chips specified in SF-3, shared by the print table.
export const fundScoresColumns = ["Fund", "Member", "Band", "Score", "Rank", "Change", "Flags"] as const;
const metricNames: Record<string, string> = { ir: "IR", pe: "PE", median: "Median", hit: "Hit", capture: "Capture", sortino: "Sortino", ter: "TER" };

export function countLine(counts: FundScoresCounts): string {
  return `${counts.scored} of ${counts.total} funds scored; ${counts.not_scored} not scored yet`;
}
export function rankText(row: Pick<FundScoreRow, "rank" | "peer_count">): string {
  return row.rank === null || row.peer_count === null ? "—" : `${row.rank} of ${row.peer_count}`;
}
export function mobileRankText(row: Pick<FundScoreRow, "rank" | "peer_count">): string {
  const rank = rankText(row);
  return rank === "—" ? rank : `${fundScoresColumns[4]} ${rank}`;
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
    const metric = key.startsWith("data_incomplete:") ? metricNames[key.slice("data_incomplete:".length)] : undefined;
    return metric ? [`DATA INCOMPLETE: ${metric}`] : [];
  });
}
