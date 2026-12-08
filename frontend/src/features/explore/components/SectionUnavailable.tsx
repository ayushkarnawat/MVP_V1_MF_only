import { exploreCopy as copy } from "../exploreCopy";

export interface SectionUnavailableProps {
  title: string;
  /** Bold line under the title. Defaults to the holdings wording; other sections pass a generic one. */
  headline?: string;
  /** A display string, not an API code: callers map API reason codes to copy before passing it in. */
  reason?: string;
}

export function SectionUnavailable({ title, headline = copy.states.holdingsUnavailable, reason }: SectionUnavailableProps) {
  const effectiveReason = reason ?? copy.states.sectionUnavailable;

  return (
    <section
      data-testid="ex-state-unavailable"
      className="border border-[var(--ui-border)]"
      style={{
        background: "var(--ui-elevated)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <h3
        style={{
          margin: 0,
          fontFamily: "var(--font-display)",
          fontSize: "var(--type-h2-size)",
          fontWeight: "var(--type-h2-weight)",
          color: "var(--ui-text)",
        }}
      >
        {title}
      </h3>
      <div
        style={{
          textAlign: "center",
          padding: "var(--space-3) var(--space-2)",
        }}
      >
        <p
          style={{
            margin: 0,
            fontSize: "var(--type-body-medium-size)",
            fontWeight: "var(--type-h2-weight)",
            color: "var(--ui-text)",
          }}
        >
          {headline}
        </p>
        <p
          style={{
            margin: 0,
            marginTop: "var(--space-1)",
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {effectiveReason}
        </p>
      </div>
    </section>
  );
}
