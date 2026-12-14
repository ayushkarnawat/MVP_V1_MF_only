import { exploreCopy as copy } from "../exploreCopy";

export interface OverlapChipProps {
  overlapPct: string;
  partial?: boolean;
}

export function OverlapChip({ overlapPct, partial = false }: OverlapChipProps) {
  return (
    <p
      data-testid="ex-fit-chip"
      style={{
        margin: 0,
        fontFamily: "var(--font-body)",
        fontSize: "var(--type-caption-size)",
        lineHeight: "var(--type-caption-line-height)",
        color: "var(--ui-text-muted)",
      }}
    >
      {partial ? <>{copy.fitCard.chipAtLeast}{" "}</> : null}
      <strong
        className="tnum"
        style={{
          fontFamily: "var(--font-display)",
          fontWeight: "var(--type-h2-weight)",
          color: "var(--ui-text)",
        }}
      >
        {overlapPct}%
      </strong>{" "}
      {copy.fitCard.chipSuffix}
    </p>
  );
}
