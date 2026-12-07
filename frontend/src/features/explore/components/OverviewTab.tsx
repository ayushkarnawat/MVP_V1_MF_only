import type { ReactNode } from "react";
import { StatBand } from "@/features/individual-fund/overview/StatBand";
import type { ScoreResponse } from "@/features/individual-fund/types";
import type { FundSection } from "@/features/individual-fund/useFundSection";
import type { OverviewResult, SummaryResponse } from "../types";
import { FundFactsBand } from "./FundFactsBand";

export interface OverviewTabProps {
  summary: SummaryResponse;
  overview: OverviewResult;
  fitSlot: ReactNode;
  calcSlot: ReactNode;
}

const DISABLED_SCORE: FundSection<ScoreResponse> = {
  status: "unavailable",
  data: null,
  reason: "score_off",
  error: null,
  retry: () => {},
};

export function OverviewTab({ summary, overview, fitSlot, calcSlot }: OverviewTabProps) {
  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      {summary.held && (
        <StatBand summary={summary} mode="explore" score={DISABLED_SCORE} />
      )}
      <FundFactsBand facts={overview.facts} asOf={overview.as_of} />
      <div data-testid="ex-fund-fit-slot">{fitSlot}</div>
      <div data-testid="ex-fund-calc-slot">{calcSlot}</div>
    </div>
  );
}
