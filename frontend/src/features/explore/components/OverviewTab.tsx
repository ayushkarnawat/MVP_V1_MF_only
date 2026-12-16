import type { ReactNode } from "react";
import { StatBand } from "@/features/individual-fund/overview/StatBand";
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
        <StatBand summary={summary} mode="explore" />
      )}
      {/* section order follows mockup S25 (owner decision 8 Dec evening, item 2); SimilarFunds and the calc slot are not drawn there and follow the strip */}
      <div data-testid="ex-ov-two" className="grid grid-cols-1 lg:grid-cols-[1.5fr_1fr]" style={{ gap: "var(--space-4)", alignItems: "start" }}>
        <div data-testid="ex-ov-col-main" style={{ display: "grid", gap: "var(--space-4)" }}>
          <FundFactsBand facts={overview.facts} asOf={overview.as_of} glance={overview.glance} />
          <OverviewSimpleWords schemeId={summary.scheme.id} category={summary.scheme.category} />
        </div>
        <div data-testid="ex-ov-col-side" style={{ display: "grid", gap: "var(--space-4)" }}>
          <ReportCard card={overview.report_card} categoryLabel={summary.scheme.category} />
          <ContextNumber
            data={overview.numbers_with_context}
            rankVisible={
              !(overview.report_card.status === "ready" && (overview.report_card.pool.flag === "not_ranked" || overview.report_card.rank_visible === false)) &&
              !(overview.glance.category_rank?.status === "unavailable" && overview.glance.category_rank.reason === "not_ranked")
            }
          />
          <div data-testid="ex-fund-fit-slot">{fitSlot}</div>
        </div>
      </div>
      <WhatChangedStrip data={overview.what_changed} />
      {showSimilar(summary) && <SimilarFunds schemeId={summary.scheme.id} />}
      <div data-testid="ex-fund-calc-slot">{calcSlot}</div>
    </div>
  );
}
