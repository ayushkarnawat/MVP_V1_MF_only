import { useEffect, useRef, useState } from "react";
import { SectionState } from "../individual-fund/components/SectionState";
import { CompareTray } from "./components/CompareTray";
import { EmptyState } from "./components/EmptyState";
import { StaleNotice } from "./components/StaleNotice";
import { WatchlistRow } from "./components/WatchlistRow";
import { exploreCopy, exploreWatchlistCopy as copy } from "./exploreCopy";
import { formatDate } from "./exploreFormat";
import { useWatchlist } from "./useWatchlist";

export default function WatchlistPage() {
  const { status, rows, setAlerts, remove, error, retry } = useWatchlist();
  const [busyId, setBusyId] = useState<string | null>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const tableRef = useRef<HTMLTableElement>(null);
  const pendingRemoveIndexRef = useRef<number | null>(null);

  useEffect(() => {
    const removedIdx = pendingRemoveIndexRef.current;
    if (removedIdx === null) return;
    pendingRemoveIndexRef.current = null;

    if (rows.length === 0) {
      titleRef.current?.focus();
      return;
    }

    const switches =
      tableRef.current?.querySelectorAll<HTMLButtonElement>(
        '[data-testid="ex-watch-alerts"]',
      ) ?? [];
    if (switches.length > 0) {
      const nextIndex = Math.min(removedIdx, switches.length - 1);
      switches[nextIndex]?.focus();
    } else {
      titleRef.current?.focus();
    }
  }, [rows]);

  async function handleAlerts(schemeId: string, alerts: boolean) {
    setBusyId(schemeId);
    try {
      await setAlerts(schemeId, alerts);
    } finally {
      setBusyId(null);
    }
  }

  async function handleRemove(schemeId: string) {
    const idx = rows.findIndex((row) => row.scheme_id === schemeId);
    pendingRemoveIndexRef.current = idx >= 0 ? idx : 0;
    setBusyId(schemeId);
    try {
      await remove(schemeId);
    } finally {
      setBusyId(null);
    }
  }

  const navDates = rows
    .map((row) => row.nav_date)
    .filter((date): date is string => Boolean(date))
    .sort();
  const oldestNavDate = navDates[0] ?? null;
  const newestNavDate = navDates[navDates.length - 1] ?? null;
  const hasStale = rows.some((row) => row.data_flags.includes("stale_price"));

  const subtitleText =
    rows.length === 1
      ? copy.subtitle
          .replace("{count} funds", copy.fundSingular.replace("{count}", "1"))
          .replace("{date}", newestNavDate ? formatDate(newestNavDate) : "—")
      : copy.subtitle
          .replace("{count}", String(rows.length))
          .replace("{date}", newestNavDate ? formatDate(newestNavDate) : "—");

  const headerCellStyle = {
    padding: "var(--space-2) var(--space-3)",
    borderBottom: "1px solid var(--ui-divider)",
    fontFamily: "var(--type-body-font)",
    fontSize: "var(--type-caption-size)",
    fontWeight: "var(--type-body-medium-weight)",
    lineHeight: "var(--type-caption-line-height)",
    color: "var(--ui-text-muted)",
    textAlign: "left",
    whiteSpace: "nowrap",
  } as const;

  const rightHeaderCellStyle = {
    ...headerCellStyle,
    textAlign: "right",
  } as const;

  return (
    <div
      data-testid="ex-watch-page"
      style={{
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--type-body-font)",
        color: "var(--ui-text)",
      }}
    >
      {/* X3-12: the compare tray strip sits at the top of every Explore list page; it renders nothing when empty. */}
      <CompareTray />
      <nav
        data-testid="ex-watch-crumb"
        aria-label={copy.watchlist}
        style={{
          fontSize: "var(--type-caption-size)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        <span>{copy.explore}</span>{" "}
        <span aria-hidden="true">{exploreCopy.category.crumbSeparator}</span>{" "}
        <span
          style={{
            color: "var(--ui-text)",
            fontWeight: "var(--type-h2-weight)",
          }}
        >
          {copy.watchlist}
        </span>
      </nav>

      <header
        style={{
          display: "grid",
          gap: "var(--space-1)",
        }}
      >
        <h1
          ref={titleRef}
          tabIndex={-1}
          data-testid="ex-watch-title"
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
            color: "var(--ui-text)",
            outline: "none",
          }}
        >
          {copy.title}
        </h1>
        {status === "ready" && rows.length > 0 && (
          <p
            data-testid="ex-watch-subtitle"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {subtitleText}
          </p>
        )}
      </header>

      {error && (
        <div
          data-testid="ex-watch-error"
          role="status"
          style={{
            padding: "var(--space-2) var(--space-3)",
            borderRadius: "var(--radius-sm)",
            background: "var(--neg-bg)",
            color: "var(--neg-text)",
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
          }}
        >
          {error}
        </div>
      )}

      <SectionState status={status} label={copy.section} onRetry={retry}>
        {rows.length === 0 ? (
          <div data-testid="ex-watch-empty">
            <EmptyState
              title={copy.emptyTitle}
              description={copy.emptyDescription}
            />
          </div>
        ) : (
          <div style={{ display: "grid", gap: "var(--space-3)" }}>
            {hasStale && oldestNavDate && (
              <StaleNotice asOf={oldestNavDate} />
            )}

            <div
              style={{
                background: "var(--ui-elevated)",
                border: "1px solid var(--ui-border)",
                borderRadius: "var(--radius-lg)",
                overflowX: "auto",
              }}
            >
              <table
                ref={tableRef}
                data-testid="ex-watch-table"
                style={{
                  width: "100%",
                  borderCollapse: "collapse",
                }}
              >
                <thead>
                  <tr>
                    <th scope="col" style={headerCellStyle}>
                      {copy.fund}
                    </th>
                    <th scope="col" style={rightHeaderCellStyle}>
                      {copy.nav}
                    </th>
                    <th scope="col" style={rightHeaderCellStyle}>
                      {copy.return1y}
                    </th>
                    <th scope="col" style={rightHeaderCellStyle}>
                      {copy.return3y}
                    </th>
                    <th scope="col" style={rightHeaderCellStyle}>
                      {copy.cost}
                    </th>
                    <th scope="col" style={headerCellStyle}>
                      {copy.changed}
                    </th>
                    <th scope="col" style={rightHeaderCellStyle}>
                      {copy.alerts}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <WatchlistRow
                      key={row.scheme_id}
                      row={row}
                      onAlerts={handleAlerts}
                      onRemove={handleRemove}
                      busy={busyId === row.scheme_id}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </SectionState>
    </div>
  );
}
