import { useEffect, useId, useState } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatDate, formatPercent } from "@/lib/format";
import { getRollingStats } from "../api";
import { exploreCopy, explorePerformanceCopy as copy } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import type { RollingStats, RollingUnavailable, RollingWindow, TenYearReady, RollingTenYearShort } from "../types";
import { NavRangeChart } from "./NavRangeChart";
import type { RollingStatsCardProps } from "./RollingStatsCard.props";

const WINDOWS: readonly RollingWindow[] = [12, 36, 60, 84, 120];
const TILE_KEYS = [
  "average",
  "best",
  "worst",
  "share_positive",
  "median",
  "share_beating_benchmark",
  "category_median",
] as const;

function isAbortError(error: unknown): boolean {
  if (error instanceof Error && error.name === "AbortError") return true;
  if (typeof error === "object" && error !== null && "name" in error) {
    return (error as { name: unknown }).name === "AbortError";
  }
  return false;
}

const cardStyle: React.CSSProperties = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  display: "grid",
  gap: "var(--space-3)",
  fontFamily: "var(--font-body)",
};

const headingStyle: React.CSSProperties = {
  margin: 0,
  fontFamily: "var(--type-h2-font)",
  fontSize: "var(--type-body-size)",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text)",
};

const tileStyle: React.CSSProperties = {
  background: "var(--ui-card)",
  border: "1px solid var(--ui-divider)",
  borderRadius: "var(--radius-md)",
  padding: "var(--space-3)",
  display: "grid",
  gap: "var(--space-1)",
  alignContent: "start",
};

const captionStyle: React.CSSProperties = {
  margin: 0,
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

const tileValueStyle: React.CSSProperties = {
  fontFamily: "var(--font-display)",
  fontSize: "var(--type-data-large-size)",
  fontWeight: "var(--type-data-large-weight)",
  lineHeight: "var(--type-data-large-line-height)",
  color: "var(--ui-text)",
  fontVariantNumeric: "tabular-nums",
};

const unavailableTextStyle: React.CSSProperties = {
  margin: 0,
  fontSize: "var(--type-body-size)",
  lineHeight: "var(--type-body-line-height)",
  color: "var(--ui-text-muted)",
};

function renderTenYear(tenYear: TenYearReady | RollingTenYearShort | RollingUnavailable) {
  if (tenYear.status === "unavailable") {
    const message =
      tenYear.reason === "history_under_10_years"
        ? copy.tenYearShort.replace("{date}", formatDate(tenYear.first_price_date))
        : copy.unavailable[tenYear.reason];
    return (
      <div style={cardStyle}>
        <p data-testid="ex-perf-ten-year-unavailable" style={unavailableTextStyle}>
          {message}
        </p>
      </div>
    );
  }

  const tiles = [
    {
      key: "thisFund",
      label: copy.thisFund,
      value: formatPercent(tenYear.fund_pct, { digits: 1 }),
    },
    {
      key: "benchmark",
      label: copy.benchmark,
      value:
        tenYear.benchmark_pct != null
          ? formatPercent(tenYear.benchmark_pct, { digits: 1 })
          : "—",
    },
    {
      key: "difference",
      label: copy.difference,
      value:
        tenYear.difference_pts != null
          ? formatPoints(tenYear.difference_pts, { digits: 1 })
          : "—",
    },
  ];

  return (
    <section data-testid="ex-perf-ten-year" style={cardStyle}>
      <h2 style={headingStyle}>{copy.tenYearTitle}</h2>
      <div className="grid grid-cols-1 sm:grid-cols-3" style={{ gap: "var(--space-2)" }}>
        {tiles.map((tile) => (
          <div key={tile.key} style={tileStyle}>
            <span style={captionStyle}>{tile.label}</span>
            <b style={tileValueStyle}>{tile.value}</b>
          </div>
        ))}
      </div>
      <p style={captionStyle}>
        {copy.tenYearPeriod
          .replace("{start}", formatDate(tenYear.start_date))
          .replace("{end}", formatDate(tenYear.end_date))}
      </p>
      {tenYear.benchmark_reason != null && (
        <p style={captionStyle}>{copy.benchmarkReasons[tenYear.benchmark_reason]}</p>
      )}
    </section>
  );
}

export function RollingStatsCard({ schemeId }: RollingStatsCardProps) {
  const headingId = useId();
  const [prevSchemeId, setPrevSchemeId] = useState(schemeId);
  const [selectedWindow, setSelectedWindow] = useState<RollingWindow | undefined>(undefined);
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<{
    status: "loading" | "ready" | "error";
    data: RollingStats | RollingUnavailable | null;
    fetching: boolean;
  }>({
    status: "loading",
    data: null,
    fetching: true,
  });

  if (schemeId !== prevSchemeId) {
    setPrevSchemeId(schemeId);
    setSelectedWindow(undefined);
    setAttempt(0);
    setState({ status: "loading", data: null, fetching: true });
  }

  useEffect(() => {
    const controller = new AbortController();
    setState((prev) => ({
      status: prev.data ? prev.status : "loading",
      data: prev.data,
      fetching: true,
    }));

    getRollingStats(schemeId, selectedWindow, controller.signal)
      .then((body) => {
        if (controller.signal.aborted) return;
        setState({ status: "ready", data: body, fetching: false });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (isAbortError(error)) return;
        setState({ status: "error", data: null, fetching: false });
      });

    return () => {
      controller.abort();
    };
  }, [schemeId, selectedWindow, attempt]);

  if (state.status === "error") {
    return (
      <div data-testid="ex-perf-error">
        <SectionState
          status="error"
          label={exploreCopy.tabs.performance}
          onRetry={() => setAttempt((c) => c + 1)}
        >
          {null}
        </SectionState>
      </div>
    );
  }

  if (state.status === "loading" || state.data === null) {
    return (
      <div data-testid="ex-perf-loading">
        <SectionState status="loading" label={exploreCopy.tabs.performance}>
          {null}
        </SectionState>
      </div>
    );
  }

  if (state.data.status === "unavailable") {
    return (
      <div style={cardStyle}>
        <p data-testid="ex-perf-unavailable" style={unavailableTextStyle}>
          {copy.unavailable[state.data.reason]}
        </p>
      </div>
    );
  }

  const { rolling, ten_year, nav_range } = state.data;
  const payloadWindow =
    rolling.status === "ready" && rolling.window_months in copy.windowLabels
      ? (rolling.window_months as RollingWindow)
      : 36;
  const activeWindow: RollingWindow = selectedWindow ?? payloadWindow;

  const periodText =
    rolling.status === "ready"
      ? copy.period
          .replace("{first}", formatDate(rolling.first_window_end))
          .replace("{last}", formatDate(rolling.last_window_end))
          .replace("{n}", String(rolling.windows_counted))
      : null;

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <NavRangeChart range={nav_range} />
      {renderTenYear(ten_year)}
      <section
        data-testid="ex-perf-rolling"
        aria-labelledby={headingId}
        aria-busy={state.fetching ? "true" : undefined}
        style={{
          ...cardStyle,
          opacity: state.fetching ? 0.6 : 1,
          transition: "opacity var(--motion-fast)",
        }}
      >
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
              alignItems: "baseline",
              gap: "var(--space-2)",
            }}
          >
            <h2 id={headingId} style={headingStyle}>
              {copy.rollingTitle.replace("{window}", copy.windowLabels[activeWindow])}
            </h2>
            {periodText !== null && (
              <span data-testid="ex-perf-period" style={captionStyle}>
                {periodText}
              </span>
            )}
          </div>

          <div
            data-testid="ex-perf-window"
            role="group"
            aria-labelledby={headingId}
            style={{
              display: "inline-flex",
              flexWrap: "wrap",
              gap: "var(--space-1)",
              padding: "var(--space-1)",
              background: "var(--ui-card)",
              borderRadius: "999px",
            }}
          >
            {WINDOWS.map((w) => {
              const pressed = activeWindow === w;
              return (
                <button
                  key={w}
                  type="button"
                  aria-pressed={pressed}
                  onClick={() => setSelectedWindow(w)}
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
                  {copy.windowLabels[w]}
                </button>
              );
            })}
          </div>
        </div>

        {rolling.status === "ready" ? (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4" style={{ gap: "var(--space-2)" }}>
              {TILE_KEYS.map((key) => {
                let valueText = "—";
                let subText: string | null = null;

                if (key === "average" || key === "best" || key === "worst" || key === "median") {
                  valueText = formatPercent(rolling[key], { digits: 1 });
                } else if (key === "share_positive") {
                  valueText = formatPercent(rolling.share_positive, { digits: 0 });
                  subText = copy.ofPeriods;
                } else if (key === "share_beating_benchmark") {
                  if (rolling.share_beating_benchmark != null) {
                    valueText = formatPercent(rolling.share_beating_benchmark, { digits: 0 });
                    subText = copy.ofPeriods;
                  }
                } else if (key === "category_median") {
                  valueText = "—";
                  subText = copy.categoryMedianMissing;
                }

                return (
                  <div key={key} data-testid="ex-perf-tile" data-key={key} style={tileStyle}>
                    <span style={captionStyle}>{copy.tileLabels[key]}</span>
                    <b data-testid="ex-perf-tile-value" style={tileValueStyle}>
                      {valueText}
                    </b>
                    {subText !== null && <span style={captionStyle}>{subText}</span>}
                  </div>
                );
              })}
            </div>

            <p data-testid="ex-perf-benchmark" style={captionStyle}>
              {rolling.benchmark.status === "ready"
                ? copy.benchmarkLine.replace("{label}", rolling.benchmark.label)
                : copy.benchmarkReasons[rolling.benchmark.reason]}
            </p>
          </>
        ) : (
          <p data-testid="ex-perf-rolling-unavailable" style={unavailableTextStyle}>
            {rolling.reason === "history_too_short"
              ? copy.historyShort
                  .replace("{needed}", String(rolling.months_needed))
                  .replace("{held}", String(rolling.months_held))
              : copy.unavailable[rolling.reason]}
          </p>
        )}
      </section>
    </div>
  );
}
