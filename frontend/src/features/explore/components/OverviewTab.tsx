import type { ReactNode } from "react";
import { StatBand } from "@/features/individual-fund/overview/StatBand";
import type { ScoreResponse } from "@/features/individual-fund/types";
import type { FundSection } from "@/features/individual-fund/useFundSection";
import type { OverviewResult, SummaryResponse } from "../types";
import { ContextNumber } from "./ContextNumber";
import { FundFactsBand } from "./FundFactsBand";
import { OverviewSimpleWords } from "./OverviewSimpleWords";
import { ReportCard } from "./ReportCard";
import { SimilarFunds } from "./SimilarFunds";
import { WhatChangedStrip } from "./WhatChangedStrip";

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

function showSimilar(summary: SummaryResponse): boolean {
  const ownOption = summary.variants?.find(v => v.scheme_id === summary.scheme.id)?.option;
  if (ownOption === "idcw_payout" || ownOption === "idcw_reinvest") return false;
  if (summary.scheme.category.startsWith("Debt Scheme")) return false;
  return true;
}

export function OverviewTab({ summary, overview, fitSlot, calcSlot }: OverviewTabProps) {
  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      {summary.held && (
        <StatBand summary={summary} mode="explore" score={DISABLED_SCORE} />
      )}
      {/* section order follows mockup S25 (owner decision 8 Dec evening, item 2); SimilarFunds and the calc slot are not drawn there and follow the strip */}
      <div data-testid="ex-ov-two" className="grid grid-cols-1 lg:grid-cols-[1.5fr_1fr]" style={{ gap: "var(--space-4)", alignItems: "start" }}>
        <div data-testid="ex-ov-col-main" style={{ display: "grid", gap: "var(--space-4)" }}>
          <FundFactsBand facts={overview.facts} asOf={overview.as_of} glance={overview.glance} />
          <OverviewSimpleWords schemeId={summary.scheme.id} category={summary.scheme.category} />
        </div>
        <div data-testid="ex-ov-col-side" style={{ display: "grid", gap: "var(--space-4)" }}>
          <ReportCard card={overview.report_card} categoryLabel={summary.scheme.category} />
          <ContextNumber data={overview.numbers_with_context} />
          <div data-testid="ex-fund-fit-slot">{fitSlot}</div>
        </div>
      </div>
      <WhatChangedStrip data={overview.what_changed} />
      {showSimilar(summary) && <SimilarFunds schemeId={summary.scheme.id} />}
      <div data-testid="ex-fund-calc-slot">{calcSlot}</div>
    </div>
  );
}
