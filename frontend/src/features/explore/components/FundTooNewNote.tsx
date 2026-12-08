import { exploreCopy as copy } from "../exploreCopy";

export interface FundTooNewNoteProps {
  yearsShown: number;
}

// At most one decimal ("1.5", not "1.4999"); a whole number prints without ".0".
function formatYears(years: number): string {
  return String(Math.round(years * 10) / 10);
}

export function FundTooNewNote({ yearsShown }: FundTooNewNoteProps) {
  const rounded = Math.round(yearsShown * 10) / 10;
  // Only exactly one year is singular ("1 year"); 1.5 and 2 read "years".
  const yearsLine = (rounded === 1 ? copy.states.tooNew : copy.states.tooNewPlural).replace("{years}", formatYears(yearsShown));
  return (
    <div
      data-testid="ex-state-too-new"
      className="border border-[var(--ui-border)]"
      style={{
        background: "var(--ui-elevated)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "flex-end",
          gap: "var(--space-2)",
        }}
      >
        <span
          style={{
            background: "var(--warn-bg)",
            color: "var(--warn-text)",
            borderRadius: "999px",
            padding: "var(--space-1) var(--space-2)",
            fontSize: "var(--type-caption-size)",
            fontWeight: "var(--type-h1-weight)",
          }}
        >
          {copy.states.underThreeYears}
        </span>
      </div>
      {yearsShown >= 1 && (
        <p
          style={{
            margin: 0,
            marginTop: "var(--space-2)",
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text)",
          }}
        >
          {yearsLine}
        </p>
      )}
      <p
        style={{
          margin: 0,
          marginTop: "var(--space-2)",
          fontSize: "var(--type-caption-size)",
          color: "var(--ui-text-muted)",
        }}
      >
        {copy.states.underOneYear}
      </p>
    </div>
  );
}
