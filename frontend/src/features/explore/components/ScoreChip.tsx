import { formatWhole } from "@/features/individual-fund/fundFormat";
import { exploreCopy } from "../exploreCopy";
import type { ScoreChipProps } from "./ScoreChip.props";

export function ScoreChip({ score, visible }: ScoreChipProps) {
  if (!visible) return null;

  const digits = formatWhole(score);
  const numericScore = score === null ? Number.NaN : Number(score);
  const isScored = score !== null && score.trim() !== "" && Number.isFinite(numericScore);
  const clamped = isScored ? Math.min(100, Math.max(0, numericScore)) : 0;
  // Tone follows the whole number shown, so "69.6" (shown as 70) is not drawn as a caution ring.
  const ringColor = isScored && Number(digits) >= 70 ? "var(--pos)" : "var(--warn)";
  const accessibleName = isScored
    ? exploreCopy.score.accessibleName.replace("{score}", digits)
    : exploreCopy.score.notScored;

  return (
    <span
      role="img"
      aria-label={accessibleName}
      data-testid="ex-score-chip"
      style={{
        position: "relative",
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        width: "var(--space-8)",
        height: "var(--space-8)",
        borderRadius: "50%",
        flex: "none",
        fontFamily: "var(--font-display)",
        fontSize: "var(--type-caption-size)",
        fontWeight: "var(--type-display-weight)",
        lineHeight: "var(--type-caption-line-height)",
        color: isScored ? "var(--ui-text)" : "var(--ui-text-muted)",
        background: isScored
          ? `conic-gradient(${ringColor} ${clamped}%, var(--ui-divider) 0)`
          : "var(--ui-divider)",
      }}
    >
      <span
        aria-hidden="true"
        style={{
          position: "absolute",
          inset: "var(--space-1)",
          borderRadius: "50%",
          background: "var(--ui-elevated)",
        }}
      />
      <span data-testid="ex-score-chip-value" style={{ position: "relative" }}>
        {digits}
      </span>
    </span>
  );
}
