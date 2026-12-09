import { getFundScore } from "@/features/explore/api";
import { ScoreCard } from "@/features/explore/components/ScoreCard";
import type { FundScore } from "@/features/explore/types";
import { useFundSection } from "../useFundSection";
import type { FundScoreSectionProps } from "./FundScoreSection.props";
import { RiskDiagnostics } from "./RiskDiagnostics";

export function FundScoreSection({ schemeId }: FundScoreSectionProps) {
  const section = useFundSection<FundScore>(
    (signal) => getFundScore(schemeId, signal),
    [schemeId],
  );

  if (section.status !== "ready" || !section.data) {
    return null;
  }

  return (
    <div
      data-testid="fund-score-section"
      style={{ display: "grid", gap: "var(--space-3)" }}
    >
      <ScoreCard schemeId={schemeId} />
      <RiskDiagnostics displayOnly={section.data.display_only} />
    </div>
  );
}
