import { useId } from "react";
import { formatCompactRupees, formatPercent } from "@/lib/format";
import { formatAxisMonth } from "../calc/calcFormat";
import { isFallBeyondFivePct } from "../calc/replay";
import { exploreCopy as copy } from "../exploreCopy";
import type { CalcResultChartProps } from "./CalcResultChart.props";

const CHART_WIDTH = 520;
const CHART_HEIGHT = 170;
const CHART_TOP_PAD = 10;
const CHART_VIEWBOX_HEIGHT = 186;
const LABEL_Y = 182;
const LONE_POINT_RADIUS = 2;

type Coord = { x: number; y: number };

/** Runs of consecutive non-null values; a null breaks the line instead of plotting as zero. */
function buildSegments(values: ReadonlyArray<number | null>, maxVal: number): Coord[][] {
  const denom = Math.max(1, values.length - 1);
  const scale = maxVal > 0 ? (CHART_HEIGHT - CHART_TOP_PAD) / maxVal : 0;
  const segments: Coord[][] = [];
  let current: Coord[] = [];
  values.forEach((v, i) => {
    if (v === null) {
      if (current.length > 0) segments.push(current);
      current = [];
      return;
    }
    current.push({
      x: values.length === 1 ? CHART_WIDTH / 2 : (i / denom) * CHART_WIDTH,
      y: CHART_HEIGHT - v * scale,
    });
  });
  if (current.length > 0) segments.push(current);
  return segments;
}

function Line({
  values,
  maxVal,
  color,
  width,
  dashed,
}: {
  values: ReadonlyArray<number | null>;
  maxVal: number;
  color: string;
  width: string;
  dashed?: boolean;
}) {
  return (
    <>
      {buildSegments(values, maxVal).map((segment, index) =>
        segment.length === 1 ? (
          <circle key={index} cx={segment[0].x} cy={segment[0].y} r={LONE_POINT_RADIUS} fill={color} />
        ) : (
          <polyline
            key={index}
            fill="none"
            stroke={color}
            strokeWidth={width}
            strokeDasharray={dashed ? "4 3" : undefined}
            points={segment.map(({ x, y }) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ")}
          />
        )
      )}
    </>
  );
}

export function CalcResultChart({ result }: CalcResultChartProps) {
  const headingId = useId();
  const points = result.growthSeries;
  const hasBenchmark =
    result.benchmarkValue !== null &&
    points.some((p) => p.benchmarkValue !== null);
  const hasCategory =
    result.categoryValue !== null &&
    points.some((p) => p.categoryValue !== null);

  const fundVals = points.map((p) => Number(p.value));
  const investedVals = points.map((p) => Number(p.invested));
  const benchVals = hasBenchmark
    ? points.map((p) => (p.benchmarkValue !== null ? Number(p.benchmarkValue) : null))
    : [];
  const catVals = hasCategory
    ? points.map((p) => (p.categoryValue !== null ? Number(p.categoryValue) : null))
    : [];

  const maxVal = Math.max(
    1,
    ...fundVals,
    ...investedVals,
    ...benchVals.filter((v): v is number => v !== null),
    ...catVals.filter((v): v is number => v !== null)
  );
  const startLabel = points.length > 0 ? formatAxisMonth(points[0].date) : "";
  const endLabel = points.length > 1 ? formatAxisMonth(points[points.length - 1].date) : "";

  const { pct: fallPct, month: fallMonth } = result.biggestFall;
  const hasFall = fallMonth !== null && isFallBeyondFivePct(fallPct);

  return (
    <div
      data-testid="ex-calc-chart"
      className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
    >
      <div className="mb-[var(--space-3)] flex flex-wrap items-center justify-between gap-[var(--space-2)]">
        <h3
          id={headingId}
          className="font-[family-name:var(--font-display)] text-[length:var(--type-h2-size)] font-[var(--type-h2-weight)] leading-[var(--type-h2-line-height)] text-[var(--ui-text)]"
        >
          {copy.calculator.growth}
        </h3>
        <div className="flex flex-wrap items-center gap-[var(--space-3)] text-[length:var(--type-caption-size)] leading-[var(--type-caption-line-height)] text-[var(--ui-text-muted)]">
          <span className="inline-flex items-center gap-[var(--space-1)]">
            <span
              aria-hidden="true"
              className="inline-block h-[var(--space-1)] w-[var(--space-3)] rounded-full bg-[var(--pos)]"
            />
            {copy.calculator.yourValue}
          </span>
          {hasBenchmark && (
            <span className="inline-flex items-center gap-[var(--space-1)]">
              <span
                aria-hidden="true"
                className="inline-block h-[var(--space-1)] w-[var(--space-3)] rounded-full bg-[var(--c5)]"
              />
              {copy.calculator.sameMoneyBenchmark.replace(
                "{amount}",
                formatCompactRupees(result.benchmarkValue)
              )}
            </span>
          )}
          {hasCategory && (
            <span className="inline-flex items-center gap-[var(--space-1)]">
              <span
                aria-hidden="true"
                className="inline-block h-[var(--space-1)] w-[var(--space-3)] rounded-full bg-[var(--c3)]"
              />
              {copy.calculator.category}
            </span>
          )}
          <span className="inline-flex items-center gap-[var(--space-1)]">
            <span
              aria-hidden="true"
              className="inline-block w-[var(--space-3)] border-t-[length:var(--space-1)] border-dashed border-[var(--ui-text-muted)]"
            />
            {copy.calculator.moneyPutIn}
          </span>
        </div>
      </div>

      <svg
        role="img"
        aria-label={copy.calculator.growth}
        viewBox={`0 0 ${CHART_WIDTH} ${CHART_VIEWBOX_HEIGHT}`}
        className="w-full overflow-visible"
      >
        <Line values={investedVals} maxVal={maxVal} color="var(--ui-text-muted)" width="1.5" dashed />
        {hasBenchmark && <Line values={benchVals} maxVal={maxVal} color="var(--c5)" width="1.5" />}
        {hasCategory && <Line values={catVals} maxVal={maxVal} color="var(--c3)" width="1.5" dashed />}
        <Line values={fundVals} maxVal={maxVal} color="var(--pos)" width="2.5" />
        {startLabel && (
          <text
            x="2"
            y={LABEL_Y}
            fill="var(--ui-text-muted)"
            className="text-[length:var(--type-caption-size)]"
          >
            {startLabel}
          </text>
        )}
        {endLabel && (
          <text
            x={CHART_WIDTH - 2}
            y={LABEL_Y}
            textAnchor="end"
            fill="var(--ui-text-muted)"
            className="text-[length:var(--type-caption-size)]"
          >
            {endLabel}
          </text>
        )}
      </svg>

      <p
        data-testid="ex-calc-insight"
        className="mt-[var(--space-3)] text-[length:var(--type-caption-size)] leading-[var(--type-caption-line-height)] text-[var(--ui-text-muted)]"
      >
        {hasFall
          ? copy.calculator.insightFall
              .replace("{pct}", formatPercent(fallPct, { digits: 0 }))
              .replace("{month}", formatAxisMonth(fallMonth))
          : copy.calculator.noFall}
      </p>
    </div>
  );
}
