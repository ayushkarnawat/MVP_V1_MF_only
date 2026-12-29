import { useCallback, useEffect, useId, useState, type CSSProperties } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { CircleLayer } from "@/shell";
import { formatDate, formatRupees } from "@/lib/format";
import { getFundGrowth } from "../api";
import { exploreGrowthReturnsCopy as copy, explorePerformanceCopy } from "../exploreCopy";
import type { GrowthPeriod, GrowthReady, PerfUnavailable } from "../types";
import type { GrowthChartProps } from "./GrowthChart.props";

const PERIODS: readonly GrowthPeriod[] = ["1M", "3M", "6M", "1Y", "3Y", "5Y", "10Y", "max"];
const CHART_WIDTH = 320;
const CHART_HEIGHT = 110;
const PAD_X = 10;
const PAD_Y = 12;
const LONE_POINT_RADIUS = 2;
const GRID_YS = [20, 55, 90] as const;

type Coord = { x: number; y: number };

type LoadState =
  | { status: "loading"; schemeId: string; data: null }
  | { status: "error"; schemeId: string; data: null }
  | { status: "ready"; schemeId: string; data: GrowthReady | PerfUnavailable };

const cardStyle: CSSProperties = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  display: "grid",
  gap: "var(--space-3)",
  fontFamily: "var(--font-body)",
  color: "var(--ui-text)",
  minWidth: 0,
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

const unavailableTextStyle: CSSProperties = {
  margin: 0,
  fontSize: "var(--type-body-size)",
  lineHeight: "var(--type-body-line-height)",
  color: "var(--ui-text-muted)",
};

const controlsRowStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  justifyContent: "space-between",
  gap: "var(--space-2)",
};

const periodGroupStyle: CSSProperties = {
  display: "inline-flex",
  flexWrap: "wrap",
  gap: "var(--space-1)",
  padding: "var(--space-1)",
  background: "var(--ui-card)",
  borderRadius: "999px",
};

const legendStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  gap: "var(--space-3)",
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

const legendItemStyle: CSSProperties = {
  display: "inline-flex",
  alignItems: "center",
  gap: "var(--space-1)",
};

const swatchStyle: CSSProperties = {
  display: "inline-block",
  width: "var(--space-2)",
  height: "var(--space-2)",
  borderRadius: "calc(var(--space-1) / 2)",
  flexShrink: 0,
};

function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
}

function isAbortError(error: unknown): boolean {
  if (error instanceof Error && error.name === "AbortError") return true;
  if (typeof error === "object" && error !== null && "name" in error) {
    return (error as { name: unknown }).name === "AbortError";
  }
  return false;
}

// Decimal rule: Number() is used here only for SVG pixel coordinates; displayed figures use formatters on the decimal strings.
function buildSegments(
  values: ReadonlyArray<string | null>,
  minVal: number,
  maxVal: number,
): Coord[][] {
  const count = values.length;
  const denom = Math.max(1, count - 1);
  const spanY = CHART_HEIGHT - 2 * PAD_Y;
  const spanX = CHART_WIDTH - 2 * PAD_X;
  const range = maxVal - minVal;
  const segments: Coord[][] = [];
  let current: Coord[] = [];

  values.forEach((raw, i) => {
    if (raw === null) {
      if (current.length > 0) segments.push(current);
      current = [];
      return;
    }
    const v = Number(raw);
    const x = count === 1 ? CHART_WIDTH / 2 : PAD_X + (i / denom) * spanX;
    const y = range === 0 ? CHART_HEIGHT / 2 : CHART_HEIGHT - PAD_Y - ((v - minVal) / range) * spanY;
    current.push({ x, y });
  });

  if (current.length > 0) segments.push(current);
  return segments;
}

function SeriesLines({
  values,
  minVal,
  maxVal,
  color,
  width,
}: {
  values: ReadonlyArray<string | null>;
  minVal: number;
  maxVal: number;
  color: string;
  width: string;
}) {
  return (
    <>
      {buildSegments(values, minVal, maxVal).map((segment, index) =>
        segment.length === 1 ? (
          <circle
            key={index}
            cx={segment[0].x.toFixed(1)}
            cy={segment[0].y.toFixed(1)}
            r={LONE_POINT_RADIUS}
            fill={color}
          />
        ) : (
          <polyline
            key={index}
            fill="none"
            stroke={color}
            strokeWidth={width}
            points={segment.map(({ x, y }) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ")}
          />
        ),
      )}
    </>
  );
}

function unavailableMessage(reason: string): string {
  return Object.hasOwn(explorePerformanceCopy.unavailable, reason)
    ? explorePerformanceCopy.unavailable[reason as keyof typeof explorePerformanceCopy.unavailable]
    : explorePerformanceCopy.categoryMedianMissing;
}

export function GrowthChart({ schemeId }: GrowthChartProps) {
  const headingId = useId();
  const [choice, setChoice] = useState<{ schemeId: string; period: GrowthPeriod } | null>(null);
  const [retryTick, setRetryTick] = useState(0);
  const [state, setState] = useState<LoadState>({ status: "loading", schemeId, data: null });

  const requested: GrowthPeriod | undefined =
    choice?.schemeId === schemeId ? choice.period : undefined;

  const retry = useCallback(() => {
    setRetryTick((t) => t + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setState((prev) =>
      prev.schemeId === schemeId && prev.data !== null
        ? { status: "ready", schemeId, data: prev.data }
        : { status: "loading", schemeId, data: null },
    );

    getFundGrowth(schemeId, requested, controller.signal)
      .then((body) => {
        if (controller.signal.aborted) return;
        setState({ status: "ready", schemeId, data: body });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || isAbortError(error)) return;
        setState({ status: "error", schemeId, data: null });
      });

    return () => {
      controller.abort();
    };
  }, [schemeId, requested, retryTick]);

  const activeData = state.schemeId === schemeId ? state.data : null;
  const readyData = state.status === "ready" && activeData?.status === "ready" ? activeData : null;
  const pressedPeriod: GrowthPeriod | undefined = readyData ? readyData.period : requested;

  const hasBenchmark =
    readyData !== null &&
    readyData.benchmark.status === "ready" &&
    readyData.points.some((point) => point.benchmark !== null);

  let minVal = 0;
  let maxVal = 0;
  if (readyData !== null && readyData.points.length > 0) {
    const numericValues: number[] = [];
    for (const point of readyData.points) {
      numericValues.push(Number(point.fund));
      if (hasBenchmark && point.benchmark !== null) {
        numericValues.push(Number(point.benchmark));
      }
    }
    minVal = Math.min(...numericValues);
    maxVal = Math.max(...numericValues);
  }

  const fundValues = readyData ? readyData.points.map((point) => point.fund) : [];
  const benchmarkValues = readyData ? readyData.points.map((point) => point.benchmark) : [];
  const fundCount = fundValues.filter((v) => v !== null).length;
  const benchmarkCount = benchmarkValues.filter((v) => v !== null).length;
  const lastPoint = readyData && readyData.points.length > 0 ? readyData.points[readyData.points.length - 1] : null;

  const captionText =
    readyData && lastPoint
      ? hasBenchmark && lastPoint.benchmark !== null
        ? fill(copy.growthCaption, {
            start: formatDate(readyData.start_date),
            end: formatDate(readyData.end_date),
            fund: formatRupees(lastPoint.fund),
            benchmark: formatRupees(lastPoint.benchmark),
          })
        : fill(copy.growthCaptionNoBenchmark, {
            start: formatDate(readyData.start_date),
            end: formatDate(readyData.end_date),
            fund: formatRupees(lastPoint.fund),
          })
      : "";

  return (
    <section data-testid="ex-perf-growth" aria-labelledby={headingId} style={cardStyle}>
      <div style={headerRowStyle}>
        <h2 id={headingId} style={headingStyle}>
          {copy.growthTitle}
        </h2>
        <span style={captionStyle}>{copy.growthSub}</span>
      </div>

      <div style={controlsRowStyle}>
        <div
          data-testid="ex-perf-growth-period"
          role="group"
          aria-labelledby={headingId}
          style={periodGroupStyle}
        >
          {PERIODS.map((period) => {
            const pressed = pressedPeriod === period;
            return (
              <button
                key={period}
                type="button"
                aria-pressed={pressed}
                onClick={() => setChoice({ schemeId, period })}
                className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                style={{
                  border: "none",
                  borderRadius: "999px",
                  padding: "var(--space-1) var(--space-3)",
                  background: pressed ? "var(--ui-elevated)" : "transparent",
                  boxShadow: pressed ? "var(--shadow-md)" : "none",
                  color: pressed ? "var(--ui-text)" : "var(--ui-text-muted)",
                  fontFamily: "var(--font-body)",
                  fontSize: "var(--type-caption-size)",
                  fontWeight: "var(--type-body-medium-weight)",
                  cursor: "pointer",
                }}
              >
                {copy.periodLabels[period]}
              </button>
            );
          })}
        </div>

        {readyData !== null && (
          <div data-testid="ex-perf-growth-legend" style={legendStyle}>
            <span style={legendItemStyle}>
              <i aria-hidden="true" style={{ ...swatchStyle, background: "var(--c2)" }} />
              <span>{copy.legendFund}</span>
            </span>
            {hasBenchmark && (
              <span style={legendItemStyle}>
                <i aria-hidden="true" style={{ ...swatchStyle, background: "var(--c3)" }} />
                <span>{copy.legendBenchmark}</span>
              </span>
            )}
            <span data-testid="ex-perf-growth-category" style={legendItemStyle}>
              <i
                aria-hidden="true"
                style={{ ...swatchStyle, background: "var(--ui-text-muted)", opacity: 0.8 }}
              />
              <span>{copy.legendCategory}</span>{" "}
              <span>{explorePerformanceCopy.categoryMedianMissing}</span>
            </span>
          </div>
        )}
      </div>

      {state.status === "loading" && (
        <div data-testid="ex-perf-growth-loading">
          <SectionState status="loading" label={copy.growthTitle}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "error" && (
        <div data-testid="ex-perf-growth-error">
          <SectionState status="error" label={copy.growthTitle} onRetry={retry}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "ready" && activeData?.status === "unavailable" && (
        <p data-testid="ex-perf-growth-unavailable" style={unavailableTextStyle}>
          {unavailableMessage(activeData.reason)}
        </p>
      )}

      {readyData !== null && (
        <>
          <figure
            data-testid="ex-perf-growth-figure"
            style={{ margin: 0, display: "grid", gap: "var(--space-2)" }}
          >
            <div style={{ position: "relative" }}>
            <svg
              viewBox={`0 0 ${CHART_WIDTH} ${CHART_HEIGHT}`}
              role="img"
              aria-label={copy.growthChartName}
              style={{ width: "100%", height: "auto", display: "block" }}
            >
              <g stroke="var(--ui-divider)" strokeWidth="0.6">
                {GRID_YS.map((y) => (
                  <line key={y} x1={PAD_X} y1={y} x2={CHART_WIDTH - PAD_X} y2={y} />
                ))}
              </g>
              {hasBenchmark && (
                <g
                  data-testid="ex-perf-growth-series"
                  data-series="benchmark"
                  data-points={String(benchmarkCount)}
                >
                  <SeriesLines
                    values={benchmarkValues}
                    minVal={minVal}
                    maxVal={maxVal}
                    color="var(--c3)"
                    width="1.5"
                  />
                </g>
              )}
              <g
                data-testid="ex-perf-growth-series"
                data-series="fund"
                data-points={String(fundCount)}
              >
                <SeriesLines
                  values={fundValues}
                  minVal={minVal}
                  maxVal={maxVal}
                  color="var(--c2)"
                  width="2"
                />
              </g>
            </svg>
            <CircleLayer
              chart="explore_growth"
              period={pressedPeriod ?? "1Y"}
              scheme_id={schemeId}
              series={[
                {
                  key: "fund",
                  name: copy.legendFund,
                  color: "var(--c2)",
                  values: fundValues.map(v => (v === null ? null : Number(v))),
                },
                ...(hasBenchmark
                  ? [
                      {
                        key: "benchmark",
                        name: copy.legendBenchmark,
                        color: "var(--c3)",
                        values: benchmarkValues.map(v => (v === null ? null : Number(v))),
                      },
                    ]
                  : []),
              ]}
              dates={readyData.points.map(p => p.date)}
              toX={i => {
                const count = readyData.points.length;
                const denom = Math.max(1, count - 1);
                return count === 1 ? CHART_WIDTH / 2 : PAD_X + (i / denom) * (CHART_WIDTH - 2 * PAD_X);
              }}
              toY={v => {
                const range = maxVal - minVal;
                return range === 0
                  ? CHART_HEIGHT / 2
                  : CHART_HEIGHT - PAD_Y - ((v - minVal) / range) * (CHART_HEIGHT - 2 * PAD_Y);
              }}
              width={CHART_WIDTH}
              height={CHART_HEIGHT}
              top={PAD_Y}
              bottom={PAD_Y}
            />
            </div>
            <figcaption style={captionStyle}>{captionText}</figcaption>
          </figure>

          {readyData.clamped && (
            <p data-testid="ex-perf-growth-clamped" style={captionStyle}>
              {fill(copy.growthClamped, { date: formatDate(readyData.start_date) })}
            </p>
          )}

          {readyData.benchmark.status === "unavailable" && (
            <p data-testid="ex-perf-growth-benchmark-note" style={captionStyle}>
              {explorePerformanceCopy.benchmarkReasons[readyData.benchmark.reason]}
            </p>
          )}
        </>
      )}
    </section>
  );
}
