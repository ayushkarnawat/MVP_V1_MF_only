import type { ContractAScoreCard } from "@/types/qaFixes";
import type { FundScore, ScoreUnavailable } from "../types";

export type ScoreCardProps = {
  schemeId: string;
  /** Optional pre-fetched score payload (e.g. shared from ExploreFundPage). */
  prefetched?: FundScore | ContractAScoreCard | ScoreUnavailable | null;
};
