import { exploreScoreCardCopy } from "@/features/explore/exploreCopy";

/** Renders the methodology not-advice sentence for fund scores. */
export function ScoreDisclaimer() {
  return (
    <p
      data-testid="qf-sc-disclaimer"
      style={{
        margin: 0,
        fontSize: "var(--type-caption-size)",
        lineHeight: "var(--type-caption-line-height)",
        color: "var(--ui-text-muted)",
      }}
    >
      {exploreScoreCardCopy.disclaimer}
    </p>
  );
}
