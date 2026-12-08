import { useId, useState } from "react";
import { exploreCopy as copy } from "../exploreCopy";
import type { CategoryExplainerProps } from "./CategoryExplainer.props";

export function CategoryExplainer({ explainer }: CategoryExplainerProps) {
  const [expanded, setExpanded] = useState(false);
  const moreId = useId();

  if (!explainer) {
    return null;
  }

  return (
    <section
      data-testid="ex-cat-explainer"
      style={{
        display: "grid",
        gap: "var(--space-2)",
        padding: "var(--space-4)",
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        fontFamily: "var(--font-body)",
      }}
    >
      <h2
        style={{
          margin: 0,
          fontFamily: "var(--font-display)",
          fontSize: "var(--type-h2-size)",
          fontWeight: "var(--type-h2-weight)",
          lineHeight: "var(--type-h2-line-height)",
          color: "var(--ui-text)",
        }}
      >
        {copy.category.explainerTitle}
      </h2>
      <p
        style={{
          margin: 0,
          fontSize: "var(--type-body-size)",
          lineHeight: "var(--type-body-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        {explainer.invests}{" "}
        <button
          type="button"
          aria-expanded={expanded}
          // The controlled block exists only while expanded, so the id is referenced only then.
          aria-controls={expanded ? moreId : undefined}
          onClick={() => setExpanded((prev) => !prev)}
          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
          style={{
            background: "transparent",
            border: "none",
            padding: 0,
            color: "var(--pos-text)",
            fontFamily: "inherit",
            fontSize: "inherit",
            fontWeight: "var(--type-body-medium-weight)",
            cursor: "pointer",
          }}
        >
          {expanded ? copy.category.readLess : copy.category.readMore}
        </button>
      </p>
      {expanded && (
        <div
          id={moreId}
          data-testid="ex-cat-explainer-more"
          style={{
            display: "grid",
            gap: "var(--space-2)",
          }}
        >
          {([explainer.drivers, explainer.risks, explainer.horizon, explainer.costs] as const).map(
            (paragraph, index) => (
              <p
                key={index}
                style={{
                  margin: 0,
                  fontSize: "var(--type-body-size)",
                  lineHeight: "var(--type-body-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {paragraph}
              </p>
            )
          )}
        </div>
      )}
    </section>
  );
}
