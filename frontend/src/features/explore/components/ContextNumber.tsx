import { formatPercent } from "@/lib/format";
import { exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import { formatRatio } from "../exploreFormat";
import type { ContextNumberProps } from "./ContextNumber.props";

const DASH = "—";

/** Row of key fund metrics placed against similar funds. */
export function ContextNumber({ data, rankVisible = true }: ContextNumberProps) {
  if (data.status === "unavailable") {
    return null;
  }

  return (
    <section
      data-testid="ex-ov-context"
      aria-label={copy.contextTitle}
      style={{
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--font-body)",
      }}
    >
      <h2
        style={{
          margin: 0,
          fontFamily: "var(--type-h2-font)",
          fontSize: "var(--type-body-size)",
          fontWeight: "var(--type-h2-weight)",
          color: "var(--ui-text)",
        }}
      >
        {copy.contextTitle}
      </h2>

      <div
        className="grid grid-cols-2 lg:grid-cols-5"
        style={{ gap: "var(--space-3)" }}
      >
        {data.items.map((item) => {
          const valueText =
            item.value == null
              ? DASH
              : item.unit === "ratio"
                ? formatRatio(item.value)
                : formatPercent(item.value, { digits: 1 });

          const placementText =
            !rankVisible
              ? null
              : item.placement != null
              ? copy.contextBetter.replace(
                  "{pct}",
                  formatPercent(item.placement.pct, { digits: 0 }),
                )
              : item.placement_reason === "pool_under_minimum"
                ? copy.contextNoPlacement
                : null;

          return (
            <div
              key={item.key}
              data-testid="ex-ov-context-item"
              data-key={item.key}
              style={{
                background: "var(--ui-card)",
                border: "1px solid var(--ui-divider)",
                borderRadius: "var(--radius-md)",
                padding: "var(--space-3)",
                display: "grid",
                gap: "var(--space-1)",
                alignContent: "start",
              }}
            >
              <span
                style={{
                  fontSize: "var(--type-caption-size)",
                  color: "var(--ui-text-muted)",
                  lineHeight: "var(--type-caption-line-height)",
                }}
              >
                {copy.contextLabels[item.key]}
              </span>
              <b
                data-testid="ex-ov-context-value"
                style={{
                  fontFamily: "var(--type-data-large-font)",
                  fontSize: "var(--type-data-large-size)",
                  fontWeight: "var(--type-data-large-weight)",
                  lineHeight: "var(--type-data-large-line-height)",
                  color: "var(--ui-text)",
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                {valueText}
              </b>
              {placementText !== null && (
                <span
                  data-testid="ex-ov-context-placement"
                  style={{
                    fontSize: "var(--type-caption-size)",
                    color: "var(--ui-text-muted)",
                    lineHeight: "var(--type-caption-line-height)",
                  }}
                >
                  {placementText}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
