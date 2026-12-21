import { formatPercent } from "@/lib/format";
import { exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import { formatRatio } from "../exploreFormat";
import type { ContextNumberProps } from "./ContextNumber.props";

const DASH = "—";
const SHORT_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatMonthYear(ym: string | null | undefined): string | null {
  if (!ym) return null;
  const match = ym.trim().match(/^(\d{4})-(\d{2})$/);
  if (!match) return null;
  const monthIdx = Number(match[2]) - 1;
  if (monthIdx < 0 || monthIdx > 11) return null;
  return copy.expenseAsOf
    .replace("{month}", SHORT_MONTHS[monthIdx])
    .replace("{year}", match[1]);
}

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
          const fallbackTer =
            item.value == null && item.key === "ter" ? item.expense_ratio_value : null;
          const effectiveValue = item.value ?? fallbackTer ?? null;
          const valueText =
            effectiveValue == null
              ? DASH
              : item.unit === "ratio"
                ? formatRatio(effectiveValue)
                : formatPercent(effectiveValue, { digits: item.key === "ter" ? 2 : 1 });
          const asOfText =
            item.key === "ter" ? formatMonthYear(item.expense_ratio_as_of) : null;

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
              {asOfText !== null && (
                <span
                  data-testid="ex-ov-context-as-of"
                  style={{
                    fontSize: "var(--type-caption-size)",
                    color: "var(--ui-text-muted)",
                    lineHeight: "var(--type-caption-line-height)",
                  }}
                >
                  {asOfText}
                </span>
              )}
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
