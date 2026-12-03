import { useEffect, useState } from "react";
import { formatLongDate } from "../../lib/istTime";
import type { TodayPage as TodayPageData } from "../../lib/adminTypes";
import { DataThisMonth } from "./DataThisMonth";
import type { TodayFixture } from "./fixtures";
import { NeedsAPerson } from "./NeedsAPerson";
import { RecentRuns } from "./RecentRuns";
import { fetchToday } from "./todayApi";
import { todayCopy as copy } from "./todayCopy";
import { TodayTiles } from "./TodayTiles";
import "./todayPage.css";

interface TodayPageProps {
  initialData?: TodayPageData | TodayFixture;
  nowIso?: string;
}

export function TodayPage({ initialData, nowIso }: TodayPageProps) {
  const [data, setData] = useState<TodayPageData | TodayFixture | undefined>(
    initialData,
  );
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    if (initialData !== undefined) return;
    void fetchToday()
      .then(setData)
      .catch(() => {});
  }, [initialData]);

  async function handleRefresh() {
    if (refreshing) return;
    setRefreshing(true);
    try {
      const next = await fetchToday();
      setData(next);
    } catch {
      // handled by adminFetch
    } finally {
      setRefreshing(false);
    }
  }

  const subtitle = data
    ? `${formatLongDate(nowIso ?? data.generated_at)}${copy.subtitleSuffix}`
    : copy.subtitle;

  return (
    <div className="ad-today">
      <div className="ad-today-ph">
        <div>
          <h1 className="ad-today-h1">{copy.title}</h1>
          <div className="ad-today-sub">{subtitle}</div>
        </div>
        <div>
          <button
            type="button"
            className="ad-today-refresh"
            data-testid="mf-ad-today-refresh"
            data-clickable
            data-effect="refresh-today"
            disabled={refreshing}
            onClick={handleRefresh}
          >
            <svg
              viewBox="0 0 24 24"
              width="14"
              height="14"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4" />
            </svg>
            {copy.refresh}
          </button>
        </div>
      </div>

      {data ? (
        <>
          <TodayTiles tiles={data.tiles} />
          <div className="ad-today-row2">
            <NeedsAPerson
              count={data.needs_a_person.count}
              lines={data.needs_a_person.lines}
            />
            <DataThisMonth bars={data.data_this_month} />
          </div>
          <RecentRuns runs={data.recent_runs} />
        </>
      ) : null}
    </div>
  );
}
