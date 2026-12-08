import { useEffect, useRef, useState, type CSSProperties } from "react";
import { exploreAumFlowsCopy as copy } from "../exploreCopy";
import { formatCroreFromRupees } from "../exploreFormat";
import type { FlowPoint } from "../types";
import type { FlowsChartProps } from "./FlowsChart.props";
import { monthLabel } from "./MonthPicker";
import { TermTip } from "./TermTip";

const WIDE_SLOT_PX = 96;

const cardStyle: CSSProperties = {
  margin: 0,
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  display: "grid",
  gap: "var(--space-3)",
  fontFamily: "var(--font-body)",
  color: "var(--ui-text)",
};

const headerRowStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  alignItems: "baseline",
  justifyContent: "space-between",
  gap: "var(--space-2)",
};

const headingStyle: CSSProperties = {
  margin: 0,
  fontFamily: "var(--font-display)",
  fontSize: "var(--type-h2-size)",
  fontWeight: "var(--type-h2-weight)",
  lineHeight: "var(--type-h2-line-height)",
  color: "var(--ui-text)",
};

const captionStyle: CSSProperties = {
  margin: 0,
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

const srHiddenReasonStyle: CSSProperties = {
  position: "absolute",
  width: "1px",
  height: "1px",
  padding: 0,
  margin: "-1px",
  overflow: "hidden",
  clip: "rect(0, 0, 0, 0)",
  whiteSpace: "nowrap",
  border: 0,
};

const visibleReasonStyle: CSSProperties = {
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
  textAlign: "center",
  overflowWrap: "break-word",
};

const popoverReasonStyle: CSSProperties = {
  position: "absolute",
  left: "50%",
  top: "50%",
  transform: "translate(-50%, -50%)",
  zIndex: 2,
  minWidth: "calc(var(--space-16) * 2)",
  padding: "var(--space-2)",
  borderRadius: "var(--radius-sm)",
  background: "var(--ui-tooltip-bg)",
  color: "var(--ui-tooltip-text)",
  boxShadow: "var(--shadow-md)",
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  textAlign: "center",
};

function parseMagnitude(raw: string | null): number {
  if (raw === null) return 0;
  const parsed = Number(raw);
  return Number.isFinite(parsed) ? parsed : 0;
}

function computeMaxAbs(series: readonly FlowPoint[]): number {
  let max = 0;
  for (const point of series) {
    const market = parseMagnitude(point.market_move);
    const flow = parseMagnitude(point.flow);
    const posStack = (market > 0 ? market : 0) + (flow > 0 ? flow : 0);
    const negStack = (market < 0 ? -market : 0) + (flow < 0 ? -flow : 0);
    max = Math.max(max, Math.abs(market), Math.abs(flow), posStack, negStack);
  }
  return max > 0 ? max : 1;
}

interface FlowSlotProps {
  point: FlowPoint;
  maxAbs: number;
}

function FlowSlot({ point, maxAbs }: FlowSlotProps) {
  const slotRef = useRef<HTMLDivElement | null>(null);
  const [isWide, setIsWide] = useState(false);
  const [revealed, setRevealed] = useState(false);

  const missingEstimate = point.flow === null;

  useEffect(() => {
    const el = slotRef.current;
    if (!el || !missingEstimate || typeof ResizeObserver === "undefined") return;
    const update = () => {
      setIsWide(el.getBoundingClientRect().width >= WIDE_SLOT_PX);
    };
    update();
    const observer = new ResizeObserver(update);
    observer.observe(el);
    return () => observer.disconnect();
  }, [missingEstimate]);

  const marketVal = parseMagnitude(point.market_move);
  const flowVal = parseMagnitude(point.flow);

  const posSegments: Array<{ key: string; testId: string; heightPct: number; bg: string }> = [];
  const negSegments: Array<{ key: string; testId: string; heightPct: number; bg: string }> = [];

  if (!missingEstimate) {
    if (point.market_move !== null) {
      const seg = {
        key: "market",
        testId: "ex-aum-seg-market",
        heightPct: (Math.abs(marketVal) / maxAbs) * 100,
        bg: "var(--pos)",
      };
      if (marketVal >= 0) posSegments.push(seg);
      else negSegments.push(seg);
    }
    const flowSeg = {
      key: "flow",
      testId: "ex-aum-seg-flow",
      heightPct: (Math.abs(flowVal) / maxAbs) * 100,
      bg: "var(--c3)",
    };
    if (flowVal >= 0) posSegments.push(flowSeg);
    else negSegments.push(flowSeg);
  }

  const needsReveal = missingEstimate && point.flow_reason !== null && !isWide;

  return (
    <div
      ref={slotRef}
      data-testid="ex-aum-flow-period"
      data-period={point.period}
      data-flow-reason={point.flow_reason ?? undefined}
      onMouseEnter={needsReveal ? () => setRevealed(true) : undefined}
      onMouseLeave={needsReveal ? () => setRevealed(false) : undefined}
      style={{
        flex: 1,
        minWidth: 0,
        height: "100%",
        display: "flex",
        flexDirection: "column",
        gap: "var(--space-1)",
        position: "relative",
        borderRadius: "var(--radius-sm)",
      }}
    >
      <div
        style={{
          flex: 1,
          position: "relative",
          display: "flex",
          flexDirection: "column",
        }}
      >
        {missingEstimate && point.flow_reason !== null ? (
          <div
            style={{
              flex: 1,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              padding: "var(--space-1)",
            }}
          >
            <span
              style={
                isWide
                  ? visibleReasonStyle
                  : revealed
                    ? popoverReasonStyle
                    : srHiddenReasonStyle
              }
            >
              {copy.flowReasons[point.flow_reason]}
            </span>
          </div>
        ) : (
          <>
            <div
              style={{
                height: "50%",
                display: "flex",
                flexDirection: "column-reverse",
                justifyContent: "flex-start",
                alignItems: "stretch",
                gap: "1px",
              }}
            >
              {posSegments.map((seg) => (
                <div
                  key={seg.key}
                  data-testid={seg.testId}
                  style={{
                    width: "100%",
                    height: `${seg.heightPct}%`,
                    minHeight: "calc(var(--space-1) / 2)",
                    background: seg.bg,
                    borderRadius: "calc(var(--space-1) / 2)",
                  }}
                />
              ))}
            </div>
            <div
              style={{
                height: "50%",
                display: "flex",
                flexDirection: "column",
                justifyContent: "flex-start",
                alignItems: "stretch",
                gap: "1px",
                borderTop: "1px solid var(--ui-divider)",
              }}
            >
              {negSegments.map((seg) => (
                <div
                  key={seg.key}
                  data-testid={seg.testId}
                  style={{
                    width: "100%",
                    height: `${seg.heightPct}%`,
                    minHeight: "calc(var(--space-1) / 2)",
                    background: seg.bg,
                    borderRadius: "calc(var(--space-1) / 2)",
                  }}
                />
              ))}
            </div>
          </>
        )}
      </div>
      <span
        style={{
          ...captionStyle,
          textAlign: "center",
          whiteSpace: "nowrap",
        }}
      >
        {monthLabel(point.period)}
      </span>
    </div>
  );
}

export function FlowsChart({ series, basis }: FlowsChartProps) {
  const maxAbs = computeMaxAbs(series);

  return (
    <figure data-testid="ex-aum-flows" style={cardStyle}>
      <div style={headerRowStyle}>
        <h2 style={headingStyle}>{copy.chartTitle[basis]}</h2>
        <span style={captionStyle}>{copy.chartSub}</span>
      </div>

      <div
        role="img"
        aria-label={copy.chartName}
        style={{
          position: "relative",
          display: "flex",
          alignItems: "stretch",
          gap: "var(--space-1)",
          height: "calc(var(--space-16) * 6)",
        }}
      >
        {series.map((point) => (
          <FlowSlot key={point.period} point={point} maxAbs={maxAbs} />
        ))}
      </div>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: "var(--space-3)",
        }}
      >
        <span
          style={{
            ...captionStyle,
            display: "inline-flex",
            alignItems: "center",
            gap: "var(--space-1)",
            color: "var(--ui-text)",
          }}
        >
          <span
            aria-hidden="true"
            style={{
              width: "var(--space-2)",
              height: "var(--space-2)",
              borderRadius: "calc(var(--space-1) / 2)",
              background: "var(--pos)",
              display: "inline-block",
            }}
          />
          {copy.legendMarket}
        </span>

        <span
          style={{
            ...captionStyle,
            display: "inline-flex",
            alignItems: "center",
            gap: "var(--space-1)",
            color: "var(--ui-text)",
          }}
        >
          <span
            aria-hidden="true"
            style={{
              width: "var(--space-2)",
              height: "var(--space-2)",
              borderRadius: "calc(var(--space-1) / 2)",
              background: "var(--c3)",
              display: "inline-block",
            }}
          />
          {copy.legendFlow}
          <TermTip term="flows" label={copy.legendFlow} />
        </span>
      </div>

      <table className="sr-only" data-testid="ex-aum-flows-table">
        <caption>{copy.chartName}</caption>
        <thead>
          <tr>
            <th scope="col">{copy.columns.period[basis]}</th>
            <th scope="col">{copy.legendMarket}</th>
            <th scope="col">{copy.legendFlow}</th>
          </tr>
        </thead>
        <tbody>
          {series.map((point) => (
            <tr key={point.period}>
              <th scope="row">{monthLabel(point.period)}</th>
              {point.flow === null ? (
                <td colSpan={2}>{point.flow_reason !== null ? copy.flowReasons[point.flow_reason] : "—"}</td>
              ) : (
                <>
                  <td>{formatCroreFromRupees(point.market_move, { signed: true })}</td>
                  <td>{formatCroreFromRupees(point.flow, { signed: true })}</td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>

      <figcaption style={captionStyle}>{copy.method}</figcaption>
    </figure>
  );
}
