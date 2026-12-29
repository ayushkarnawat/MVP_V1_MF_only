import { ParentSize } from "@visx/responsive";
import { curveMonotoneX, curveStepAfter, line as d3Line } from "d3-shape";
import { useState, type PointerEvent } from "react";
import { indexFromClientX } from "../../lib/chartPointer";
import { formatCompactRupees, formatDate } from "../../lib/format";
import { niceTicks } from "../../components/ui/charts/use-morph";
import { CircleLayer } from "@/shell";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";
import type { GrowthData } from "./RealEstateDashboardPage.props";

export interface RealEstateGrowthChartProps {
  data: GrowthData;
}

type SeriesMode = "gross" | "net" | "both";

const CHART_HEIGHT = 250;
const FALLBACK_WIDTH = 680;

interface GrowthSvgProps {
  data: GrowthData;
  showGross: boolean;
  showNet: boolean;
  width: number;
}

function GrowthSvg({ data, showGross, showNet, width }: GrowthSvgProps) {
  const [hoverIndex, setHoverIndex] = useState<number | null>(null);
  const points = data.points;
  const pointCount = points.length;

  const marginLeft = 56;
  const marginRight = 16;
  const marginTop = 12;
  const marginBottom = 24;
  const plotWidth = Math.max(1, width - marginLeft - marginRight);
  const plotHeight = Math.max(1, CHART_HEIGHT - marginTop - marginBottom);

  const grossValues = points.map(p => Number(p.gross_value));
  const investedValues = points.map(p => Number(p.invested));
  const netPoints = points
    .map((p, idx) => (p.net_value !== null ? { idx, val: Number(p.net_value) } : null))
    .filter((p): p is { idx: number; val: number } => p !== null);

  const allValues = [
    ...(showGross ? grossValues : []),
    ...(showNet ? netPoints.map(p => p.val) : []),
    ...investedValues,
  ];
  const maxValue = allValues.length > 0 ? Math.max(...allValues) : 1;
  const yTicks = niceTicks(0, Math.max(1, maxValue));
  const firstTick = yTicks[0];
  const lastTick = yTicks[yTicks.length - 1];
  const span = lastTick - firstTick || 1;

  const y = (v: number) => marginTop + plotHeight * (1 - (v - firstTick) / span);
  const x = (i: number, n: number) =>
    marginLeft + (n <= 1 ? plotWidth / 2 : (i * plotWidth) / (n - 1));

  const smoothLine = d3Line<[number, number]>()
    .x(d => d[0])
    .y(d => d[1])
    .curve(curveMonotoneX);

  const stepLine = d3Line<[number, number]>()
    .x(d => d[0])
    .y(d => d[1])
    .curve(curveStepAfter);

  const seenYears = new Set<string>();
  const xTicks: { idx: number; label: string }[] = [];
  points.forEach((pt, idx) => {
    const year = pt.date.slice(0, 4);
    if (!seenYears.has(year)) {
      seenYears.add(year);
      xTicks.push({ idx, label: year });
    }
  });

  const handlePointerMove = (e: PointerEvent<SVGRectElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const idx = indexFromClientX(e.clientX, rect, pointCount, plotWidth, 0);
    setHoverIndex(idx);
  };

  const handlePointerLeave = () => {
    setHoverIndex(null);
  };

  const grossCoords = grossValues.map((v, i) => [x(i, pointCount), y(v)] as [number, number]);
  const netCoords = netPoints.map(p => [x(p.idx, pointCount), y(p.val)] as [number, number]);
  const investedCoords = investedValues.map((v, i) => [x(i, pointCount), y(v)] as [number, number]);

  const crosshairX = hoverIndex !== null ? x(hoverIndex, pointCount) : 0;
  const tooltipLeft = Math.max(0, Math.min(crosshairX + 10, width - 190));

  return (
    <div style={{ position: "relative", width: "100%", height: CHART_HEIGHT }}>
      <svg
        role="img"
        aria-label={copy.chartAriaLabel}
        viewBox={`0 0 ${width} ${CHART_HEIGHT}`}
        width="100%"
        height={CHART_HEIGHT}
      >
        {yTicks.map(tick => {
          const yPos = y(tick);
          return (
            <g key={tick}>
              <line
                data-testid="grid-line"
                x1={marginLeft}
                x2={marginLeft + plotWidth}
                y1={yPos}
                y2={yPos}
                stroke="var(--ui-divider)"
                strokeDasharray="3 3"
              />
              <text
                data-testid="y-tick"
                x={marginLeft - 8}
                y={yPos}
                textAnchor="end"
                dominantBaseline="central"
                fill="var(--ui-text-muted)"
                fontSize={11}
              >
                {tick === 0 ? "0" : formatCompactRupees(String(tick))}
              </text>
            </g>
          );
        })}

        {xTicks.map((tick, tickIdx) => {
          const isLast = tickIdx === xTicks.length - 1 && pointCount > 1;
          const isFirst = tick.idx === 0 && pointCount > 1;
          const anchor = isLast ? "end" : isFirst ? "start" : "middle";
          return (
            <text
              key={`${tick.idx}-${tick.label}`}
              data-testid="x-label"
              x={x(tick.idx, pointCount)}
              y={CHART_HEIGHT - 6}
              textAnchor={anchor}
              fill="var(--ui-text-muted)"
              fontSize={11}
            >
              {tick.label}
            </text>
          );
        })}

        {investedCoords.length > 1 && (
          <path
            data-testid="re-growth-path-invested"
            d={stepLine(investedCoords) ?? undefined}
            fill="none"
            stroke="var(--ui-text-muted)"
            strokeWidth={2}
            strokeDasharray="6 4"
          />
        )}

        {showGross && grossCoords.length > 1 && (
          <g>
            <path
              data-testid="re-growth-path-gross_value"
              d={smoothLine(grossCoords) ?? undefined}
              fill="none"
              stroke="var(--pos)"
              strokeWidth={2.5}
              strokeLinejoin="round"
            />
            <circle
              cx={grossCoords[grossCoords.length - 1][0]}
              cy={grossCoords[grossCoords.length - 1][1]}
              r={4}
              fill="var(--pos)"
            />
          </g>
        )}

        {showNet && netCoords.length === 1 && (
          <circle
            data-testid="re-growth-dot-net_value"
            cx={netCoords[0][0]}
            cy={netCoords[0][1]}
            r={4}
            fill="var(--c3)"
          />
        )}

        {showNet && netCoords.length > 1 && (
          <g>
            <path
              data-testid="re-growth-path-net_value"
              d={smoothLine(netCoords) ?? undefined}
              fill="none"
              stroke="var(--c3)"
              strokeWidth={2.5}
              strokeLinejoin="round"
            />
            <circle
              cx={netCoords[netCoords.length - 1][0]}
              cy={netCoords[netCoords.length - 1][1]}
              r={4}
              fill="var(--c3)"
            />
          </g>
        )}

        {hoverIndex !== null && (
          <line
            data-testid="crosshair"
            x1={crosshairX}
            x2={crosshairX}
            y1={marginTop}
            y2={marginTop + plotHeight}
            stroke="var(--ui-divider)"
            strokeDasharray="3 3"
          />
        )}

        <rect
          data-testid="chart-overlay"
          x={marginLeft}
          y={marginTop}
          width={plotWidth}
          height={plotHeight}
          fill="transparent"
          style={{ cursor: "crosshair" }}
          onPointerMove={handlePointerMove}
          onPointerLeave={handlePointerLeave}
        />
      </svg>

      {hoverIndex !== null && points[hoverIndex] && (
        <div
          role="tooltip"
          data-testid="chart-tooltip"
          style={{
            position: "absolute",
            top: 8,
            left: tooltipLeft,
            pointerEvents: "none",
            background: "var(--ui-tooltip-bg)",
            color: "var(--ui-tooltip-text)",
            padding: "6px 10px",
            borderRadius: 4,
            fontSize: 12,
            lineHeight: 1.4,
            whiteSpace: "nowrap",
            zIndex: 2,
          }}
        >
          <div data-testid="tooltip-title">{formatDate(points[hoverIndex].date)}</div>
          {showGross && (
            <div data-testid="tooltip-row">
              {`${copy.legendGross}: ${formatCompactRupees(points[hoverIndex].gross_value)}`}
            </div>
          )}
          {showNet && points[hoverIndex].net_value !== null && (
            <div data-testid="tooltip-row">
              {`${copy.chartSwitchNet}: ${formatCompactRupees(points[hoverIndex].net_value)}`}
            </div>
          )}
          <div data-testid="tooltip-row">
            {`${copy.legendInvested}: ${formatCompactRupees(points[hoverIndex].invested)}`}
          </div>
        </div>
      )}
      <CircleLayer
        chart="property_growth"
        period="all"
        scheme_id={data.property_id}
        series={[
          ...(showGross
            ? [{ key: "gross", name: copy.legendGross, color: "var(--pos)", values: grossValues }]
            : []),
          ...(showNet
            ? [
                {
                  key: "net",
                  name: copy.legendNet,
                  color: "var(--c3)",
                  values: points.map(p => (p.net_value !== null ? Number(p.net_value) : null)),
                },
              ]
            : []),
        ]}
        dates={points.map(p => p.date)}
        toX={i => x(i, pointCount)}
        toY={y}
        width={width}
        height={CHART_HEIGHT}
        top={marginTop}
        bottom={marginBottom}
      />
    </div>
  );
}

export function RealEstateGrowthChart({ data }: RealEstateGrowthChartProps) {
  const [mode, setMode] = useState<SeriesMode>("net");

  const showGross = mode === "gross" || mode === "both";
  const showNet = mode === "net" || mode === "both";

  const visibleSeriesMarkers = [
    ...(showGross ? [{ key: "gross_value", curve: "linear" }] : []),
    ...(showNet ? [{ key: "net_value", curve: "linear" }] : []),
    { key: "invested", curve: "step" },
  ];

  return (
    <section className="min-w-0 rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-heading text-base font-semibold text-[var(--ui-text)]">{copy.growthHeading}</h2>
          <div className="mt-0.5 font-body text-xs text-[var(--ui-text-muted)]">{copy.growthSubtitle}</div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label={copy.growthHeading}
            className="inline-flex rounded-full border border-[var(--ui-border)] bg-[var(--ui-card)] p-0.5"
          >
            <button
              type="button"
              aria-label={copy.chartSwitchGrossAria}
              aria-pressed={mode === "gross"}
              onClick={() => setMode("gross")}
              className={
                "rounded-full px-3 py-1 font-heading text-xs font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] " +
                (mode === "gross"
                  ? "bg-[var(--ui-elevated)] text-[var(--ui-text)] shadow-[var(--shadow-sm)]"
                  : "text-[var(--ui-text-muted)]")
              }
            >
              {copy.chartSwitchGross}
            </button>
            <button
              type="button"
              aria-label={copy.chartSwitchNetAria}
              aria-pressed={mode === "net"}
              onClick={() => setMode("net")}
              className={
                "rounded-full px-3 py-1 font-heading text-xs font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] " +
                (mode === "net"
                  ? "bg-[var(--ui-elevated)] text-[var(--ui-text)] shadow-[var(--shadow-sm)]"
                  : "text-[var(--ui-text-muted)]")
              }
            >
              {copy.chartSwitchNet}
            </button>
            <button
              type="button"
              aria-pressed={mode === "both"}
              onClick={() => setMode("both")}
              className={
                "rounded-full px-3 py-1 font-heading text-xs font-semibold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] " +
                (mode === "both"
                  ? "bg-[var(--ui-elevated)] text-[var(--ui-text)] shadow-[var(--shadow-sm)]"
                  : "text-[var(--ui-text-muted)]")
              }
            >
              {copy.chartSwitchBoth}
            </button>
          </div>
          <span className="relative inline-flex items-center">
            <select
              aria-label={copy.allYears}
              defaultValue="all"
              className="rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] py-1 pl-2.5 pr-6 font-body text-xs text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              <option value="all">{copy.allYears}</option>
            </select>
            <svg
              viewBox="0 0 16 16"
              width="12"
              height="12"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
              className="pointer-events-none absolute right-2 text-[var(--ui-text-muted)]"
            >
              <path d="M4 6l4 4 4-4" />
            </svg>
          </span>
        </div>
      </div>

      <div data-testid="re-growth-chart" className="mt-4 w-full min-w-0 overflow-hidden">
        <div role="group" aria-label={copy.growthHeading} className="w-full min-w-0">
          <div style={{ width: "100%", height: CHART_HEIGHT }}>
            <ParentSize debounceTime={10}>
              {({ width: parentWidth }) => (
                <GrowthSvg
                  data={data}
                  showGross={showGross}
                  showNet={showNet}
                  width={parentWidth > 0 ? parentWidth : FALLBACK_WIDTH}
                />
              )}
            </ParentSize>
          </div>
        </div>
        <div className="sr-only" aria-hidden="true">
          {visibleSeriesMarkers.map(marker => (
            <span
              key={marker.key}
              data-testid="re-growth-series"
              data-key={marker.key}
              data-curve={marker.curve}
            />
          ))}
        </div>
      </div>

      <div
        data-testid="re-growth-legend"
        className="mt-3 flex flex-wrap items-center gap-4 font-body text-xs text-[var(--ui-text-muted)]"
      >
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block h-2 w-2 rounded-full bg-[var(--pos)]" aria-hidden="true" />
          <span>{copy.legendGross}</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block h-2 w-2 rounded-full bg-[var(--c3)]" aria-hidden="true" />
          <span>{copy.legendNet}</span>
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block h-2 w-2 rounded-full bg-[var(--ui-text-muted)]" aria-hidden="true" />
          <span>{copy.legendInvested}</span>
        </span>
      </div>

      <table data-testid="re-growth-table" className="sr-only">
        <thead>
          <tr>
            <th scope="col">{copy.tableDate}</th>
            <th scope="col">{copy.legendGross}</th>
            <th scope="col">{copy.legendNet}</th>
            <th scope="col">{copy.legendInvested}</th>
          </tr>
        </thead>
        <tbody>
          {data.points.map(point => (
            <tr key={point.date}>
              <td>{formatDate(point.date)}</td>
              <td>{formatCompactRupees(point.gross_value)}</td>
              <td>{point.net_value === null ? copy.missingDash : formatCompactRupees(point.net_value)}</td>
              <td>{formatCompactRupees(point.invested)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
