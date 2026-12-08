import { useId } from "react";
import { exploreCopy, exploreHomeCopy } from "../exploreCopy";
import type { PortfolioSectionProps } from "./PortfolioSection.props";

const SERIES_COLORS = [
  "var(--c1)",
  "var(--c2)",
  "var(--c3)",
  "var(--c4)",
  "var(--c5)",
  "var(--c6)",
  "var(--c7)",
  "var(--c8)",
] as const;

// A six-row allocation is five categories plus the "Other" bucket, so its last slice takes the neutral
// disabled-text token instead of the amber series colour. Positional on purpose: no label matching.
function sliceColor(index: number, count: number): string {
  if (count === 6 && index === 5) return "var(--ui-disabled-text)";
  return SERIES_COLORS[index % SERIES_COLORS.length];
}

export function PortfolioSection({ portfolio }: PortfolioSectionProps) {
  const headingId = useId();

  return (
    <section
      data-testid="ex-home-portfolio"
      aria-labelledby={headingId}
      style={{
        display: "grid",
        gap: "var(--space-3)",
        padding: "var(--space-4)",
        borderRadius: "var(--radius-lg)",
        border: "1px solid var(--ui-border)",
        background: "var(--ui-elevated)",
        color: "var(--ui-text)",
        fontFamily: "var(--type-body-font)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "var(--space-2)",
          flexWrap: "wrap",
        }}
      >
        <h2
          id={headingId}
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
            color: "var(--ui-text)",
          }}
        >
          {exploreCopy.portfolioContext}
        </h2>
        <span
          style={{
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {portfolio.scope_label}
        </span>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(0, 1fr))",
          gap: "var(--space-2)",
        }}
      >
        <div>
          <small
            style={{
              display: "block",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {exploreHomeCopy.fundsHeld}
          </small>
          <strong
            data-testid="ex-home-funds-held"
            style={{
              display: "block",
              fontFamily: "var(--type-data-large-font)",
              fontSize: "var(--type-data-large-size)",
              fontWeight: "var(--type-data-large-weight)",
              lineHeight: "var(--type-data-large-line-height)",
            }}
          >
            {portfolio.funds_held}
          </strong>
        </div>

        <div>
          <small
            style={{
              display: "block",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {exploreHomeCopy.portfolioCategories}
          </small>
          <strong
            data-testid="ex-home-categories"
            style={{
              display: "block",
              fontFamily: "var(--type-data-large-font)",
              fontSize: "var(--type-data-large-size)",
              fontWeight: "var(--type-data-large-weight)",
              lineHeight: "var(--type-data-large-line-height)",
            }}
          >
            {portfolio.categories}
          </strong>
        </div>

        <div>
          <small
            style={{
              display: "block",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {exploreHomeCopy.largestCategory}
          </small>
          <strong
            data-testid="ex-home-largest-category"
            style={{
              display: "block",
              fontFamily: "var(--type-data-large-font)",
              fontSize: "var(--type-data-large-size)",
              fontWeight: "var(--type-data-large-weight)",
              lineHeight: "var(--type-data-large-line-height)",
            }}
          >
            {portfolio.largest_category
              ? exploreHomeCopy.largestCategoryShare(
                  portfolio.largest_category.label,
                  portfolio.largest_category.share_pct,
                )
              : null}
          </strong>
        </div>
      </div>

      {portfolio.allocation.length > 0 && (
        <div style={{ display: "grid", gap: "var(--space-2)" }}>
          <div
            aria-hidden="true"
            style={{
              display: "flex",
              height: "var(--space-3)",
              borderRadius: "999px",
              overflow: "hidden",
              gap: "var(--space-1)",
            }}
          >
            {portfolio.allocation.map((row, index) => (
              <span
                key={row.label}
                style={{
                  display: "block",
                  height: "100%",
                  width: `${row.share_pct}%`,
                  background: sliceColor(index, portfolio.allocation.length),
                }}
              />
            ))}
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: "var(--space-3)",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {portfolio.allocation.map((row, index) => (
              <span
                key={row.label}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "var(--space-1)",
                }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    display: "inline-block",
                    width: "var(--space-2)",
                    height: "var(--space-2)",
                    borderRadius: "50%",
                    background: sliceColor(index, portfolio.allocation.length),
                  }}
                />
                {exploreHomeCopy.categoryShare(row.label, row.share_pct)}
              </span>
            ))}
          </div>
        </div>
      )}

      {portfolio.not_held_categories.length > 0 && (
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "var(--space-2)",
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
          }}
        >
          <span style={{ color: "var(--ui-text-muted)" }}>
            {exploreHomeCopy.missingCategories}
          </span>
          {portfolio.not_held_categories.map((name) => (
            <a
              key={name}
              role="link"
              aria-disabled="true"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "var(--space-1)",
                padding: "var(--space-1) var(--space-3)",
                borderRadius: "999px",
                border: "1px dashed var(--pos)",
                background: "var(--pos-bg)",
                color: "var(--pos-text)",
                fontWeight: "var(--type-h1-weight)",
                textDecoration: "none",
              }}
            >
              {exploreHomeCopy.notHeldLink(name)}
            </a>
          ))}
        </div>
      )}
    </section>
  );
}
