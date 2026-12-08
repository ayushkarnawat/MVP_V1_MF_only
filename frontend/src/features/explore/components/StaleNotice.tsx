import { exploreCopy as copy } from "../exploreCopy";
import { formatDate } from "../exploreFormat";

export interface StaleNoticeProps {
  asOf: string;
  scopeLabel?: string;
}

function formatAsOfDate(asOf: string): string {
  const formatted = formatDate(asOf);
  if (formatted !== "—") {
    return formatted.replace(/^0/, "");
  }
  return asOf.trim() || formatted;
}

export function StaleNotice({ asOf, scopeLabel }: StaleNoticeProps) {
  const displayDate = formatAsOfDate(asOf);

  return (
    <div
      data-testid="ex-state-stale"
      role="status"
      aria-label={scopeLabel}
      style={{
        display: "grid",
        gap: "var(--space-2)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-3)",
          padding: "var(--space-2) var(--space-3)",
          borderRadius: "var(--radius-md)",
          background: "var(--warn-bg)",
          color: "var(--warn-text)",
          fontSize: "var(--type-caption-size)",
          fontWeight: "var(--type-h2-weight)",
        }}
      >
        <span>{copy.states.staleNotice.replace("{date}", displayDate)}</span>
        <a
          role="link"
          aria-disabled="true"
          style={{
            color: "inherit",
            textDecoration: "underline",
            cursor: "default",
            flexShrink: 0,
          }}
        >
          {copy.states.why}
        </a>
      </div>
      <p
        style={{
          margin: 0,
          fontSize: "var(--type-caption-size)",
          color: "var(--ui-text-muted)",
        }}
      >
        {copy.states.staleHelp}
      </p>
    </div>
  );
}
