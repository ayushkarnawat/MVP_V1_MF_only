import { useEffect, useState } from "react";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import { Segmented } from "../../ui/Segmented";
import "./pageSpeed.css";
import {
  fetchPageSpeed,
  formatDateRange,
  formatIndianCount,
  formatSpeedMs,
  formatTenths,
  type PageSpeedData,
  type SpeedWeek,
} from "./speedApi";
import { speedCopy as copy } from "./speedCopy";

export interface PageSpeedPageProps {
  initialData?: PageSpeedData;
}

export function PageSpeedPage({ initialData }: PageSpeedPageProps) {
  const [week, setWeek] = useState<SpeedWeek>(initialData?.week ?? "this");
  const [reply, setData] = useState<PageSpeedData | null>(initialData ?? null);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    if (initialData && week === initialData.week) {
      setData(initialData);
      setLoadError(null);
      return;
    }
    let active = true;
    const controller = new AbortController();
    setLoadError(null);
    fetchPageSpeed(week, controller.signal)
      .then((next) => {
        if (active) setData(next);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof DOMException && err.name === "AbortError") return;
        setLoadError(err instanceof Error ? err.message : copy.title);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [week, initialData]);

  // Only ever the numbers of the chosen week, also while another week is loading or could not be loaded.
  const data = reply?.week === week ? reply : null;
  const rows = data?.rows ?? [];
  const hasRows = rows.length > 0;

  let tiles: KpiTileItem[] = [];
  if (data && hasRows) {
    const slowestRow = data.slowest
      ? (rows.find((row) => row.part === data.slowest?.part) ?? rows[0])
      : undefined;
    const slowestIsSlow = (slowestRow?.slow ?? 0) > 0;
    const share = data.total_requests > 0
      ? formatTenths(Math.round((data.slow_requests * 1000) / data.total_requests))
      : formatTenths(0);

    tiles = [
      {
        key: "a",
        label: copy.tiles.slowParts,
        value: `${formatIndianCount(data.slow_parts)} of ${formatIndianCount(data.total_parts)}`,
        tone: data.slow_parts > 0 ? "warn" : "neutral",
        note: formatDateRange(data.from, data.to),
      },
      {
        key: "b",
        label: copy.tiles.slowestPart,
        value: data.slowest ? data.slowest.part : "—",
        tone: slowestIsSlow ? "neg" : "neutral",
        note: data.slowest ? `${formatSpeedMs(data.slowest.average_ms)} on average` : undefined,
      },
      {
        key: "c",
        label: copy.tiles.slowRequests,
        value: `${formatIndianCount(data.slow_requests)} of ${formatIndianCount(data.total_requests)}`,
        tone: "neutral",
        note: `${share}% of all requests`,
      },
    ];
  }

  return (
    <div className="ufa-speed-page">
      <div className="ufa-speed-ph">
        <div>
          <h1 className="ufa-speed-h1">{copy.title}</h1>
          <div className="ufa-speed-sub">{copy.subtitle}</div>
        </div>
        <Segmented
          value={week}
          onChange={setWeek}
          ariaLabel={copy.weekAriaLabel}
          items={[...copy.weeks]}
        />
      </div>

      {loadError ? (
        <div className="ufa-speed-status">
          <Banner tone="neg" role="alert">
            {loadError}
          </Banner>
        </div>
      ) : null}

      {data && hasRows ? (
        <>
          <KpiTiles columns={3} tileTestId="mf-ad-speed-tile" tiles={tiles} />
          <div style={{ height: 16 }} />
        </>
      ) : null}

      {data ? (
        <>
          <DataTable
            heads={[...copy.heads]}
            rows={rows.map((row) => [
              row.page,
              row.part,
              formatSpeedMs(row.average_ms),
              <span
                key={`${row.key}-max`}
                style={{ color: row.slow > 0 ? "var(--neg-text)" : undefined, fontWeight: 600 }}
              >
                {formatSpeedMs(row.max_ms)}
              </span>,
              `${formatIndianCount(row.slow)} of ${formatIndianCount(row.count)}`,
              formatSpeedMs(row.previous_average_ms),
            ])}
            empty={copy.empty}
          />
          <p className="ufa-kpi-note" style={{ marginTop: 12 }}>
            {copy.legend}
          </p>
        </>
      ) : null}
    </div>
  );
}
