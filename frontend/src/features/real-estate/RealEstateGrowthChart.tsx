import { useState } from "react";
import { LineAreaChart, type LineSeries } from "../../components/ui/charts/line-area-chart";
import { formatCompactRupees, formatDate } from "../../lib/format";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";
import type { GrowthData } from "./RealEstateDashboardPage.props";

export interface RealEstateGrowthChartProps {
  data: GrowthData;
}

type SeriesMode = "gross" | "net" | "both";

export function RealEstateGrowthChart({ data }: RealEstateGrowthChartProps) {
  const [mode, setMode] = useState<SeriesMode>("net");

  const showGross = mode === "gross" || mode === "both";
  const showNet = mode === "net" || mode === "both";

  const hasAllNet = data.points.every(point => point.net_value !== null);

  const chartSeries: LineSeries[] = [
    {
      key: "gross_value",
      name: copy.legendGross,
      color: "var(--pos)",
      values: data.points.map(point => Number(point.gross_value)),
      visible: showGross,
    },
    ...(hasAllNet
      ? [
          {
            key: "net_value",
            name: copy.legendNet,
            color: "var(--c3)",
            values: data.points.map(point => Number(point.net_value)),
            visible: showNet,
          },
        ]
      : []),
    {
      key: "invested",
      name: copy.legendInvested,
      color: "var(--ui-text-muted)",
      values: data.points.map(point => Number(point.invested)),
      visible: true,
      dashed: true,
    },
  ];

  const visibleSeriesMarkers = [
    ...(showGross ? [{ key: "gross_value", curve: "linear" }] : []),
    ...(showNet ? [{ key: "net_value", curve: "linear" }] : []),
    { key: "invested", curve: "step" },
  ];

  return (
    <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4">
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
          <select
            aria-label={copy.allYears}
            defaultValue="all"
            className="rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-2.5 py-1 font-body text-xs text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            <option value="all">{copy.allYears}</option>
          </select>
        </div>
      </div>

      <div data-testid="re-growth-chart" className="mt-4">
        <div role="img" aria-label={copy.growthHeading}>
          <LineAreaChart
            series={chartSeries}
            dates={data.points.map(point => point.date)}
            labels={index => formatDate(data.points[index]?.date)}
            formatValue={value => formatCompactRupees(String(value))}
            ariaLabel={copy.chartAriaLabel}
            height={190}
          />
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
