import { exploreCopy as copy } from "../exploreCopy";
import type { EmptyFilterResultProps } from "./EmptyFilterResult.props";

export function EmptyFilterResult({ onReset }: EmptyFilterResultProps) {
  return (
    <div
      data-testid="ex-state-empty-filter"
      style={{
        display: "grid",
        gap: "var(--space-3)",
        padding: "var(--space-4)",
        color: "var(--ui-text)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div>
        <h3
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
          }}
        >
          {copy.states.emptyFilterTitle}
        </h3>
      </div>
      <div
        style={{
          textAlign: "center",
          padding: "var(--space-4) var(--space-2)",
        }}
      >
        <p
          style={{
            margin: 0,
            fontSize: "var(--type-body-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-body-line-height)",
          }}
        >
          {copy.states.emptyFilterDescription}
        </p>
        <p
          style={{
            margin: 0,
            marginTop: "var(--space-1)",
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.states.emptyFilterHint}
        </p>
        <div style={{ marginTop: "var(--space-2)" }}>
          <button
            type="button"
            data-testid="ex-state-reset"
            onClick={() => onReset()}
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)] motion-reduce:transition-none"
            style={{
              background: "var(--ui-elevated)",
              color: "var(--ui-text)",
              border: "1px solid var(--ui-disabled-border)",
              borderRadius: "var(--radius-sm)",
              padding: "var(--space-2) var(--space-3)",
              fontFamily: "var(--type-body-medium-font)",
              fontSize: "var(--type-caption-size)",
              fontWeight: "var(--type-h2-weight)",
              cursor: "pointer",
            }}
          >
            {copy.states.resetFilters}
          </button>
        </div>
      </div>
    </div>
  );
}
