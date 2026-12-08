import type { CSSProperties } from "react";
import { formatCompactRupees, formatPercent } from "@/lib/format";
import { exploreCopy, exploreExpensesCopy as copy } from "../exploreCopy";
import type { LongRunLine } from "../types";
import type { LongRunEffectProps } from "./LongRunEffect.props";

const cardStyle: CSSProperties = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  fontFamily: "var(--font-body)",
};

const captionMutedStyle: CSSProperties = {
  margin: 0,
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

const BAR_COLORS: Record<LongRunLine["key"], string> = {
  this_fund: "var(--c2)",
  category_median: "var(--c3)",
  other_plan: "var(--c4)",
};

function lineLabel(line: LongRunLine, planLabel: string): string {
  if (line.key === "this_fund") {
    return copy.lineThisFund.replace("{plan}", planLabel);
  }
  if (line.key === "category_median") {
    return copy.lineCategory.replace("{plan}", planLabel);
  }
  return copy.lineOtherPlan.replace("{plan}", exploreCopy.variant[line.plan]);
}

export function LongRunEffect({ longRun, reason, planLabel }: LongRunEffectProps) {
  if (longRun === null) {
    if (reason === "plan_or_ter_unknown") {
      return (
        <div style={cardStyle}>
          <p data-testid="ex-exp-long-run-unavailable" style={captionMutedStyle}>
            {copy.longRunUnknown}
          </p>
        </div>
      );
    }
    return null;
  }

  const title = copy.longRunTitle.replace("{years}", String(longRun.years));
  const sub = copy.longRunSub
    .replace("{principal}", formatCompactRupees(longRun.principal))
    .replace("{rate}", formatPercent(longRun.gross_return_pct, { digits: 0 }));

  const maxEndValue = Math.max(
    0,
    ...longRun.lines.map((line) => Number(line.end_value)),
  );

  return (
    <figure
      data-testid="ex-exp-long-run"
      style={{
        ...cardStyle,
        margin: 0,
        display: "grid",
        gap: "var(--space-3)",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "baseline",
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <h2
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
            color: "var(--ui-text)",
          }}
        >
          {title}
        </h2>
        <span style={captionMutedStyle}>{sub}</span>
      </div>

      <table
        aria-label={title}
        style={{
          width: "100%",
          borderCollapse: "collapse",
          fontSize: "var(--type-body-size)",
          lineHeight: "var(--type-body-line-height)",
        }}
      >
        <thead>
          <tr>
            <th
              scope="col"
              style={{
                textAlign: "left",
                paddingBottom: "var(--space-2)",
                borderBottom: "1px solid var(--ui-divider)",
              }}
            />
            <th
              scope="col"
              style={{
                textAlign: "right",
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                fontWeight: "var(--type-body-weight)",
                color: "var(--ui-text-muted)",
                paddingBottom: "var(--space-2)",
                paddingLeft: "var(--space-2)",
                borderBottom: "1px solid var(--ui-divider)",
              }}
            >
              {copy.endsAt}
            </th>
          </tr>
        </thead>
        <tbody>
          {longRun.lines.map((line) => (
            <tr key={line.key} data-testid="ex-exp-long-run-line" data-key={line.key}>
              <td
                style={{
                  textAlign: "left",
                  color: "var(--ui-text)",
                  paddingTop: "var(--space-2)",
                  paddingBottom: "var(--space-2)",
                  borderBottom: "1px solid var(--ui-divider)",
                }}
              >
                {lineLabel(line, planLabel)}
              </td>
              <td
                style={{
                  textAlign: "right",
                  color: "var(--ui-text)",
                  fontWeight: "var(--type-body-medium-weight)",
                  fontVariantNumeric: "tabular-nums",
                  paddingTop: "var(--space-2)",
                  paddingBottom: "var(--space-2)",
                  paddingLeft: "var(--space-2)",
                  borderBottom: "1px solid var(--ui-divider)",
                }}
              >
                {formatCompactRupees(line.end_value)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div
        role="img"
        aria-label={copy.longRunChartName}
        style={{
          display: "grid",
          gap: "var(--space-1)",
        }}
      >
        {longRun.lines.map((line) => {
          const widthPct =
            maxEndValue > 0 ? (Number(line.end_value) / maxEndValue) * 100 : 0;
          return (
            <div
              key={line.key}
              style={{
                height: "var(--space-2)",
                width: `${widthPct.toFixed(2)}%`,
                background: BAR_COLORS[line.key],
                borderRadius: "999px",
              }}
            />
          );
        })}
      </div>

      <figcaption style={captionMutedStyle}>{copy.longRunCaption}</figcaption>
      <p style={captionMutedStyle}>{copy.illustration}</p>
    </figure>
  );
}
