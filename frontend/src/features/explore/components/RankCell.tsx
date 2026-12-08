import { exploreCopy, exploreVariantCopy } from "../exploreCopy";
import type { RankCellProps } from "./RankCell.props";

export function RankCell({ rank, visible }: RankCellProps) {
  if (!visible) return null;

  const variant = rank === null ? "none" : rank >= 1 && rank <= 3 ? "top" : "other";

  const toneStyle =
    variant === "top"
      ? { background: "var(--pos)", color: "var(--tier-1-fg)" }
      : variant === "other"
        ? { background: "var(--ui-text)", color: "var(--ui-page)" }
        : {
            background: "var(--ui-card)",
            color: "var(--ui-text-muted)",
            border: "1px solid var(--ui-divider)",
          };

  return (
    <span
      data-testid="ex-score-rank"
      data-rank={variant}
      role={rank === null ? "img" : undefined}
      aria-label={rank === null ? exploreCopy.score.notRanked : undefined}
      style={{
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        minWidth: "var(--space-6)",
        height: "var(--space-6)",
        paddingBlock: 0,
        paddingInline: "var(--space-1)",
        borderRadius: "var(--radius-sm)",
        fontFamily: "var(--font-display)",
        fontSize: "var(--type-caption-size)",
        fontWeight: "var(--type-display-weight)",
        lineHeight: "var(--type-caption-line-height)",
        ...toneStyle,
      }}
    >
      {rank === null ? exploreVariantCopy.unranked : String(rank)}
    </span>
  );
}
