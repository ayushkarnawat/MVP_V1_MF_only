import { formatNav } from "@/features/individual-fund/fundFormat";
import { formatDate, formatPercent } from "@/lib/format";
import { explorePerformanceCopy as copy } from "../exploreCopy";
import type { NavRangeChartProps } from "./NavRangeChart.props";
import { TermTip } from "./TermTip";

function isZeroDecimal(value: string): boolean {
  return /^[+-]?0+(?:\.0+)?$/.test(value.trim());
}

const cardStyle: React.CSSProperties = {
  margin: 0,
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  display: "grid",
  gap: "var(--space-2)",
  fontFamily: "var(--font-body)",
};

const captionStyle: React.CSSProperties = {
  margin: 0,
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

export function NavRangeChart({ range }: NavRangeChartProps) {
  if (range.status === "unavailable") {
    return (
      <div style={cardStyle}>
        <p
          data-testid="ex-perf-nav-range-unavailable"
          style={{
            margin: 0,
            fontSize: "var(--type-body-size)",
            lineHeight: "var(--type-body-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.unavailable[range.reason]}
        </p>
      </div>
    );
  }

  const rangeText = copy.rangeText
    .replace("{low}", formatNav(range.low_52_week))
    .replace("{high}", formatNav(range.high_52_week));

  const atHigh = isZeroDecimal(range.pct_below_high);
  const todayText = atHigh
    ? copy.todayAtHigh.replace("{nav}", formatNav(range.nav))
    : copy.todayLine
        .replace("{nav}", formatNav(range.nav))
        .replace("{pct}", formatPercent(range.pct_below_high, { digits: 1 }));

  const lowNum = Number(range.low_52_week);
  const highNum = Number(range.high_52_week);
  const navNum = Number(range.nav);
  const markerPct =
    !Number.isFinite(lowNum) ||
    !Number.isFinite(highNum) ||
    !Number.isFinite(navNum) ||
    highNum <= lowNum
      ? 100
      : Math.min(100, Math.max(0, ((navNum - lowNum) / (highNum - lowNum)) * 100));

  const datesText = copy.rangeDates
    .replace("{low}", formatDate(range.low_date))
    .replace("{high}", formatDate(range.high_date));

  return (
    <figure data-testid="ex-perf-nav-range" style={cardStyle}>
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: "var(--space-2)",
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
          {copy.rangeTitle}
        </h2>
        <TermTip term="nav" label={copy.rangeTitle} />
      </div>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "baseline",
          gap: "var(--space-1)",
          fontSize: "var(--type-body-size)",
          lineHeight: "var(--type-body-line-height)",
          color: "var(--ui-text)",
        }}
      >
        <span
          style={{
            fontWeight: "var(--type-body-medium-weight)",
            fontVariantNumeric: "tabular-nums",
          }}
        >
          {rangeText}
        </span>
        <span style={{ fontVariantNumeric: "tabular-nums" }}>{todayText}</span>
      </div>

      <div
        role="img"
        aria-label={copy.rangeChartName}
        style={{
          position: "relative",
          height: "var(--space-2)",
          borderRadius: "999px",
          background: "var(--ui-divider)",
          marginBlock: "var(--space-2)",
        }}
      >
        <div
          style={{
            position: "absolute",
            inset: 0,
            borderRadius: "999px",
            background: "var(--pos)",
          }}
        />
        <div
          style={{
            position: "absolute",
            top: "50%",
            left: `${markerPct}%`,
            transform: "translate(-50%, -50%)",
            width: "var(--space-3)",
            height: "var(--space-3)",
            borderRadius: "999px",
            background: "var(--ui-elevated)",
            border: "2px solid var(--pos)",
            boxSizing: "border-box",
          }}
        />
      </div>

      <span style={captionStyle}>{datesText}</span>
      <figcaption style={captionStyle}>{copy.rangeCaption}</figcaption>
      <p style={captionStyle}>{copy.navNote}</p>
    </figure>
  );
}
