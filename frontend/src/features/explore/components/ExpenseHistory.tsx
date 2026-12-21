import type { CSSProperties } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { useFundSection } from "@/features/individual-fund/useFundSection";
import { formatPercent } from "@/lib/format";
import { getExpenseHistory } from "../api";
import { exploreCopy, exploreExpensesCopy as copy } from "../exploreCopy";
import { formatRatio } from "../exploreFormat";
import type { ExpenseHistory as ExpenseHistoryData, TerPoint } from "../types";
import type { ExpenseHistoryProps } from "./ExpenseHistory.props";
import { LongRunEffect } from "./LongRunEffect";
import { monthLabel } from "./MonthPicker";
import { TermTip } from "./TermTip";

const CHART_WIDTH = 320;
const CHART_TOP = 20;
const CHART_MID = 55;
const CHART_BOTTOM = 90;
const CHART_LEFT = 10;
const CHART_RIGHT = 310;
const GRID_RIGHT = 316;
const POINT_RADIUS = 4;

const cardStyle: CSSProperties = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
};

const captionMutedStyle: CSSProperties = {
  margin: 0,
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

type TileSpec = {
  key: "direct" | "regular" | "category" | "change";
  label: string;
  value: string;
  note?: string;
  tone?: "pos" | "neg";
};

function buildTiles(data: ExpenseHistoryData): TileSpec[] {
  const directTile: TileSpec = {
    key: "direct",
    label: copy.tileDirect,
    value: data.direct ? formatPercent(data.direct.latest, { digits: 2 }) : "—",
  };

  const regularTile: TileSpec = {
    key: "regular",
    label: copy.tileRegular,
    value: data.regular ? formatPercent(data.regular.latest, { digits: 2 }) : "—",
  };

  const categoryLabel = data.category.plan
    ? copy.tileCategory.replace("{plan}", exploreCopy.variant[data.category.plan])
    : copy.tileCategoryNoPlan;
  const categoryTile: TileSpec = {
    key: "category",
    label: categoryLabel,
    value:
      data.category.median !== null
        ? formatPercent(data.category.median, { digits: 2 })
        : "—",
    note:
      data.category.median === null && data.category.reason !== null
        ? copy.categoryReasons[data.category.reason]
        : undefined,
  };

  let changeValue = "—";
  let changeNote: string | undefined;
  let changeTone: "pos" | "neg" | undefined;

  if (data.change_12m.value === null) {
    if (data.change_12m.reason !== null) {
      changeNote = copy.changeShort;
    }
  } else {
    const raw = data.change_12m.value;
    const num = Number(raw);
    if (num < 0) {
      changeValue = copy.changeDown.replace(
        "{pct}",
        formatPercent(raw.replace(/^-/, ""), { digits: 2 }),
      );
      changeTone = "pos";
    } else if (num > 0) {
      changeValue = copy.changeUp.replace(
        "{pct}",
        formatPercent(raw.replace(/^\+/, ""), { digits: 2 }),
      );
      changeTone = "neg";
    } else {
      changeValue = copy.changeSame;
    }
  }

  const changeTile: TileSpec = {
    key: "change",
    label: copy.tileChange,
    value: changeValue,
    note: changeNote,
    tone: changeTone,
  };

  return [directTile, regularTile, categoryTile, changeTile];
}

function projectSeries(
  series: TerPoint[],
  minTer: number,
  maxTer: number,
): Array<{ month: string; x: number; y: number }> {
  const span = maxTer - minTer;
  const pad = span > 0 ? span * 0.1 : 0.1;
  const lo = minTer - pad;
  const hi = maxTer + pad;
  const denomY = hi - lo;
  const denomX = Math.max(1, series.length - 1);

  return series.map((pt, index) => {
    const x =
      series.length === 1
        ? CHART_WIDTH / 2
        : CHART_LEFT + (index / denomX) * (CHART_RIGHT - CHART_LEFT);
    const ratioY = denomY > 0 ? (Number(pt.ter) - lo) / denomY : 0.5;
    const y = CHART_BOTTOM - ratioY * (CHART_BOTTOM - CHART_TOP);
    return { month: pt.month, x, y };
  });
}

export function ExpenseHistory({ schemeId }: ExpenseHistoryProps) {
  const section = useFundSection<ExpenseHistoryData>(
    (signal) => getExpenseHistory(schemeId, signal),
    [schemeId],
  );

  if (section.status === "loading") {
    return (
      <div data-testid="ex-exp-loading">
        <SectionState status="loading" label={exploreCopy.tabs.expenses}>
          {null}
        </SectionState>
      </div>
    );
  }

  if (section.status === "error") {
    return (
      <div data-testid="ex-exp-error">
        <SectionState
          status="error"
          label={exploreCopy.tabs.expenses}
          reason={section.reason}
          onRetry={section.retry}
        >
          {null}
        </SectionState>
      </div>
    );
  }

  if (section.status === "unavailable" || !section.data) {
    return (
      <div style={cardStyle}>
        <p data-testid="ex-exp-unavailable" style={captionMutedStyle}>
          {copy.unavailable}
        </p>
      </div>
    );
  }

  const data = section.data;
  const tiles = buildTiles(data);

  const directSeries = data.direct?.series ?? [];
  const regularSeries = data.regular?.series ?? [];
  const hasDirectSeries = data.direct !== null && directSeries.length > 0;
  const hasRegularSeries = data.regular !== null && regularSeries.length > 0;
  const hasHistory = data.direct !== null || data.regular !== null;

  const allTers = [
    ...(hasDirectSeries ? directSeries : []),
    ...(hasRegularSeries ? regularSeries : []),
  ].map((pt) => Number(pt.ter));
  const minTer = allTers.length > 0 ? Math.min(...allTers) : 0;
  const maxTer = allTers.length > 0 ? Math.max(...allTers) : 1;

  const drawnSeries: Array<{
    plan: "direct" | "regular";
    label: string;
    color: string;
    width: string;
    dashed: boolean;
    coords: Array<{ month: string; x: number; y: number }>;
  }> = [];

  if (hasDirectSeries) {
    drawnSeries.push({
      plan: "direct",
      label: exploreCopy.variant.direct,
      color: "var(--c2)",
      width: "2.5",
      dashed: false,
      coords: projectSeries(directSeries, minTer, maxTer),
    });
  }
  if (hasRegularSeries) {
    drawnSeries.push({
      plan: "regular",
      label: exploreCopy.variant.regular,
      color: "var(--c3)",
      width: "1.5",
      dashed: true,
      coords: projectSeries(regularSeries, minTer, maxTer),
    });
  }

  const planLabel = data.plan ? exploreCopy.variant[data.plan] : "";
  const historyMonths = [...new Set(drawnSeries.flatMap(series => series.coords.map(point => point.month)))].sort();

  return (
    <div
      data-testid="ex-exp-card"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        fontFamily: "var(--font-body)",
      }}
    >
      <div
        className="grid grid-cols-2 md:grid-cols-4"
        style={{ gap: "var(--space-2)" }}
      >
        {tiles.map((tile) => (
          <div
            key={tile.key}
            data-testid="ex-exp-tile"
            data-key={tile.key}
            style={{
              background: "var(--ui-card)",
              border: "1px solid var(--ui-divider)",
              borderRadius: "var(--radius-md)",
              padding: "var(--space-3)",
              display: "grid",
              gap: "var(--space-1)",
            }}
          >
            <span style={captionMutedStyle}>{tile.label}</span>
            <b
              data-testid="ex-exp-tile-value"
              data-tone={tile.tone}
              style={{
                fontFamily: "var(--type-data-large-font)",
                fontSize: "var(--type-data-large-size)",
                fontWeight: "var(--type-data-large-weight)",
                lineHeight: "var(--type-data-large-line-height)",
                fontVariantNumeric: "tabular-nums",
                color:
                  tile.tone === "pos"
                    ? "var(--pos-text)"
                    : tile.tone === "neg"
                      ? "var(--neg-text)"
                      : "var(--ui-text)",
              }}
            >
              {tile.value}
            </b>
            {tile.note && (
              <span data-testid="ex-exp-tile-note" style={captionMutedStyle}>
                {tile.note}
              </span>
            )}
          </div>
        ))}
      </div>

      <div
        className="grid grid-cols-1 lg:grid-cols-[1.62fr_1fr]"
        style={{ gap: "var(--space-4)", alignItems: "start" }}
      >
        {hasHistory && (
          <figure
            data-testid="ex-exp-history"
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
              <div
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "var(--space-1)",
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
                  {copy.historyTitle}
                </h2>
                <TermTip term="expense_ratio" label={copy.historyTitle} />
              </div>
              <span style={captionMutedStyle}>{copy.historySub}</span>
            </div>

            <svg
              role="img"
              aria-label={copy.historyChartName}
              viewBox={`0 0 ${CHART_WIDTH} 110`}
              style={{ width: "100%", height: "auto", overflow: "visible" }}
            >
              <g stroke="var(--ui-divider)" strokeWidth="1">
                <line x1={CHART_LEFT} y1={CHART_TOP} x2={GRID_RIGHT} y2={CHART_TOP} />
                <line x1={CHART_LEFT} y1={CHART_MID} x2={GRID_RIGHT} y2={CHART_MID} />
                <line x1={CHART_LEFT} y1={CHART_BOTTOM} x2={GRID_RIGHT} y2={CHART_BOTTOM} />
              </g>
              {drawnSeries.map((series) =>
                series.coords.length === 1 ? (
                  <circle
                    key={series.plan}
                    data-testid="ex-exp-history-series"
                    data-plan={series.plan}
                    data-points="1"
                    cx={series.coords[0].x}
                    cy={series.coords[0].y}
                    r={POINT_RADIUS}
                    fill={series.color}
                  />
                ) : (
                  <g key={series.plan}>
                    <polyline
                      data-testid="ex-exp-history-series"
                      data-plan={series.plan}
                      data-points={String(series.coords.length)}
                      fill="none"
                      stroke={series.color}
                      strokeWidth={series.width}
                      strokeDasharray={series.dashed ? "4 3" : undefined}
                      points={series.coords
                        .map(({ x, y }) => `${x.toFixed(1)},${y.toFixed(1)}`)
                        .join(" ")}
                    />
                    {series.coords.map((pt) => (
                      <circle
                        key={pt.month}
                        cx={pt.x}
                        cy={pt.y}
                        r={POINT_RADIUS}
                        fill={series.color}
                      />
                    ))}
                  </g>
                ),
              )}
            </svg>

            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                alignItems: "center",
                justifyContent: "space-between",
                gap: "var(--space-2)",
              }}
            >
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  alignItems: "center",
                  gap: "var(--space-3)",
                }}
              >
                {drawnSeries.map((series) => (
                  <span
                    key={series.plan}
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: "var(--space-1)",
                      fontSize: "var(--type-caption-size)",
                      lineHeight: "var(--type-caption-line-height)",
                      color: "var(--ui-text-muted)",
                    }}
                  >
                    <span
                      aria-hidden="true"
                      style={
                        series.dashed
                          ? {
                              display: "inline-block",
                              width: "var(--space-3)",
                              borderTopWidth: "var(--space-1)",
                              borderTopStyle: "dashed",
                              borderTopColor: series.color,
                            }
                          : {
                              display: "inline-block",
                              width: "var(--space-3)",
                              height: "var(--space-1)",
                              borderRadius: "999px",
                              background: series.color,
                            }
                      }
                    />
                    <span>{series.label}</span>
                  </span>
                ))}
              </div>
              {data.history_from !== null && (
                <span data-testid="ex-exp-history-from" style={captionMutedStyle}>
                  {copy.historyFrom.replace("{month}", monthLabel(data.history_from))}
                </span>
              )}
            </div>

            <table className="sr-only" data-testid="ex-exp-history-table">
              <caption>{copy.historyTable.caption}</caption>
              <thead>
                {drawnSeries.length === 2 ? <>
                  <tr><td /><th scope="colgroup" colSpan={2}>{copy.historyTable.ratio}</th></tr>
                  <tr><th scope="col">{copy.historyTable.month}</th>{drawnSeries.map(series => <th key={series.plan} scope="col">{series.label}</th>)}</tr>
                </> : <tr><th scope="col">{copy.historyTable.month}</th><th scope="col">{copy.historyTable.ratio}</th></tr>}
              </thead>
              <tbody>{historyMonths.map(month => (
                <tr key={month}>
                  <th scope="row">{monthLabel(month)}</th>
                  {drawnSeries.map(series => {
                    const point = data[series.plan]?.series.find(point => point.month === month);
                    return <td key={series.plan}>{point ? formatRatio(point.ter, 2) : copy.historyTable.empty}</td>;
                  })}
                </tr>
              ))}</tbody>
            </table>
            <figcaption style={captionMutedStyle}>{copy.historyCaption}</figcaption>
          </figure>
        )}

        <LongRunEffect
          longRun={data.long_run}
          reason={data.long_run_reason}
          planLabel={planLabel}
        />
      </div>
    </div>
  );
}
