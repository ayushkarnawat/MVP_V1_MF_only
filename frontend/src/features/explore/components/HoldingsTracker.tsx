import { useCallback, useEffect, useRef, useState, type CSSProperties } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatDate, formatPercent } from "@/lib/format";
import { AppLink } from "@/shell/nav/AppLink";
import { paths } from "@/shell/nav/paths";
import { getHoldingsChanges, getHoldingsMonths } from "../api";
import {
  exploreHoldingsTrackerCopy as copy,
  exploreMonthPickerCopy,
} from "../exploreCopy";
import { formatCompactCount, formatPoints } from "../exploreFormat";
import type {
  ChangeCounts,
  HoldingsChanges,
  HoldingsMonths,
  HoldingsUnavailable,
} from "../types";
import { ChangeBadge } from "./ChangeBadge";
import type { HoldingsTrackerProps } from "./HoldingsTracker.props";
import { MonthPicker, monthLabel } from "./MonthPicker";
import { SectionUnavailable } from "./SectionUnavailable";

const fill = (template: string, values: Record<string, string | number>) =>
  template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));

const COUNT_ORDER: Array<keyof ChangeCounts> = [
  "new",
  "exited",
  "increased",
  "decreased",
  "unchanged",
  "renamed",
];

const CHIP_STYLES: Record<keyof ChangeCounts, Pick<CSSProperties, "background" | "color">> = {
  new: { background: "var(--pos-bg)", color: "var(--pos-text)" },
  increased: { background: "var(--pos-bg)", color: "var(--pos-text)" },
  exited: { background: "var(--neg-bg)", color: "var(--neg-text)" },
  decreased: { background: "var(--neg-bg)", color: "var(--neg-text)" },
  unchanged: { background: "var(--ui-card)", color: "var(--ui-text-muted)" },
  renamed: { background: "var(--ui-card)", color: "var(--ui-text-muted)" },
};

const COLUMN_ENTRIES = Object.entries(copy.columns) as Array<
  [keyof typeof copy.columns, string]
>;

const SUMMARY_KEYS = ["top5", "top10", "count", "biggest"] as const;

const INITIAL_ROW_LIMIT = 10;

export function HoldingsTracker({ schemeId }: HoldingsTrackerProps) {
  const [monthsData, setMonthsData] = useState<HoldingsMonths | HoldingsUnavailable | null>(null);
  const [changesData, setChangesData] = useState<HoldingsChanges | HoldingsUnavailable | null>(null);
  const [chosenMonth, setChosenMonth] = useState<string>("");
  const [initialLoading, setInitialLoading] = useState(true);
  const [initialError, setInitialError] = useState(false);
  const [monthLoading, setMonthLoading] = useState(false);
  const [monthError, setMonthError] = useState(false);
  const [showAll, setShowAll] = useState(false);

  const initialControllerRef = useRef<AbortController | null>(null);
  const monthControllerRef = useRef<AbortController | null>(null);

  const loadInitial = useCallback(() => {
    initialControllerRef.current?.abort();
    monthControllerRef.current?.abort();
    const controller = new AbortController();
    initialControllerRef.current = controller;

    setInitialLoading(true);
    setInitialError(false);
    setMonthLoading(false);
    setMonthError(false);
    setShowAll(false);

    Promise.all([
      getHoldingsMonths(schemeId, controller.signal),
      getHoldingsChanges(schemeId, undefined, controller.signal),
    ])
      .then(([monthsRes, changesRes]) => {
        if (controller.signal.aborted) return;
        setMonthsData(monthsRes);
        setChangesData(changesRes);
        if (monthsRes.status === "ready") {
          setChosenMonth(monthsRes.latest_month);
        }
        setInitialLoading(false);
      })
      .catch(() => {
        if (controller.signal.aborted) return;
        setInitialError(true);
        setInitialLoading(false);
      });
  }, [schemeId]);

  useEffect(() => {
    loadInitial();
    return () => {
      initialControllerRef.current?.abort();
      monthControllerRef.current?.abort();
    };
  }, [loadInitial]);

  const loadMonth = useCallback(
    (month: string) => {
      monthControllerRef.current?.abort();
      const controller = new AbortController();
      monthControllerRef.current = controller;

      setMonthLoading(true);
      setMonthError(false);
      setShowAll(false);

      getHoldingsChanges(schemeId, month, controller.signal)
        .then((res) => {
          if (controller.signal.aborted) return;
          setChangesData(res);
          setMonthLoading(false);
        })
        .catch(() => {
          if (controller.signal.aborted) return;
          setMonthError(true);
          setMonthLoading(false);
        });
    },
    [schemeId],
  );

  const handleMonthChange = (nextMonth: string) => {
    setChosenMonth(nextMonth);
    loadMonth(nextMonth);
  };

  if (initialLoading) {
    return (
      <section data-testid="ex-track-card">
        <div data-testid="ex-track-loading">
          <SectionState status="loading" label={copy.tableTitle}>
            {null}
          </SectionState>
        </div>
      </section>
    );
  }

  if (initialError || !monthsData || !changesData) {
    return (
      <section data-testid="ex-track-card">
        <div data-testid="ex-track-error">
          <SectionState status="error" label={copy.tableTitle} onRetry={loadInitial}>
            {null}
          </SectionState>
        </div>
      </section>
    );
  }

  if (
    monthsData.status === "unavailable" ||
    (changesData.status === "unavailable" && changesData.reason === "no_holdings")
  ) {
    return (
      <section data-testid="ex-track-card">
        <div data-testid="ex-track-unavailable">
          <SectionUnavailable title={copy.tableTitle} />
        </div>
      </section>
    );
  }

  const readyChanges = changesData.status === "ready" ? changesData : null;
  const hasShortHistory = monthsData.months.some((m) => m.reason === "before_history_start");

  const renderUnavailableMessage = (unavail: HoldingsUnavailable) => {
    if (unavail.reason === "no_equity_holdings") {
      return copy.noEquity;
    }
    if (unavail.reason === "not_disclosed" || unavail.reason === "before_history_start") {
      return unavail.month !== undefined
        ? fill(copy.monthNotHeld, {
            month: exploreMonthPickerCopy.notHeld(monthLabel(unavail.month), unavail.reason),
          })
        : copy.notHeldReasons[unavail.reason];
    }
    return copy.notHeldReasons.not_disclosed;
  };

  const renderSummaryValue = (key: (typeof SUMMARY_KEYS)[number], data: HoldingsChanges) => {
    if (key === "top5") return formatPercent(data.summary.top5_weight, { digits: 1 });
    if (key === "top10") return formatPercent(data.summary.top10_weight, { digits: 1 });
    if (key === "count") return String(data.summary.stock_count);
    return data.summary.biggest_increase ? data.summary.biggest_increase.name : formatPoints(null);
  };

  const visibleRows =
    readyChanges && !showAll
      ? readyChanges.rows.slice(0, INITIAL_ROW_LIMIT)
      : readyChanges?.rows ?? [];

  return (
    <section
      data-testid="ex-track-card"
      style={{
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "var(--space-2)",
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-2)" }}>
          {readyChanges &&
            COUNT_ORDER.map((key) => {
              const count = readyChanges.counts[key];
              if (count === null) return null;
              if (key === "renamed" && count <= 0) return null;
              return (
                <span
                  key={key}
                  data-testid="ex-track-count"
                  data-kind={key}
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    padding: "var(--space-1) var(--space-2)",
                    borderRadius: "var(--radius-sm)",
                    fontSize: "var(--type-caption-size)",
                    fontWeight: "var(--type-h2-weight)",
                    lineHeight: "var(--type-caption-line-height)",
                    ...CHIP_STYLES[key],
                  }}
                >
                  {fill(copy.countLabels[key], { n: count })}
                </span>
              );
            })}
        </div>

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "var(--space-2)",
          }}
        >
          <MonthPicker
            months={monthsData.months}
            value={chosenMonth}
            onChange={handleMonthChange}
          />
          {readyChanges && readyChanges.comparison !== null && (
            <span
              data-testid="ex-track-compare"
              style={{
                fontSize: "var(--type-caption-size)",
                color: "var(--ui-text-muted)",
              }}
            >
              {fill(
                readyChanges.comparison.gap_months > 0 ? copy.compareGap : copy.compare,
                { previous: monthLabel(readyChanges.comparison.previous_month) },
              )}
            </span>
          )}
          {readyChanges && readyChanges.comparison === null && (
            <span
              data-testid="ex-track-no-comparison"
              style={{
                fontSize: "var(--type-caption-size)",
                color: "var(--ui-text-muted)",
              }}
            >
              {copy.noComparison}
            </span>
          )}
        </div>
      </div>

      {monthLoading ? (
        <div data-testid="ex-track-loading">
          <SectionState status="loading" label={copy.tableTitle}>
            {null}
          </SectionState>
        </div>
      ) : monthError ? (
        <div data-testid="ex-track-error">
          <SectionState
            status="error"
            label={copy.tableTitle}
            onRetry={() => loadMonth(chosenMonth)}
          >
            {null}
          </SectionState>
        </div>
      ) : changesData.status === "unavailable" ? (
        <div
          className="border border-[var(--ui-border)]"
          style={{
            background: "var(--ui-elevated)",
            borderRadius: "var(--radius-lg)",
            padding: "var(--space-4)",
          }}
        >
          <p
            data-testid="ex-track-unavailable"
            style={{
              margin: 0,
              fontSize: "var(--type-body-size)",
              color: "var(--ui-text-muted)",
            }}
          >
            {renderUnavailableMessage(changesData)}
          </p>
        </div>
      ) : (
        readyChanges && (
          <>
            <div
              className="border border-[var(--ui-border)]"
              style={{
                background: "var(--ui-elevated)",
                borderRadius: "var(--radius-lg)",
                padding: "var(--space-4)",
                display: "grid",
                gap: "var(--space-3)",
              }}
            >
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  gap: "var(--space-2)",
                }}
              >
                <h3
                  style={{
                    margin: 0,
                    fontFamily: "var(--font-display)",
                    fontSize: "var(--type-h2-size)",
                    fontWeight: "var(--type-h2-weight)",
                    color: "var(--ui-text)",
                  }}
                >
                  {copy.tableTitle}
                </h3>
                <span
                  data-testid="ex-track-asof"
                  style={{
                    fontSize: "var(--type-caption-size)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  {fill(copy.asOf, { date: formatDate(readyChanges.disclosure_as_of) })}
                </span>
              </div>

              <div style={{ overflowX: "auto" }}>
                <table
                  data-testid="ex-track-table"
                  aria-label={copy.tableTitle}
                  style={{
                    width: "100%",
                    borderCollapse: "collapse",
                    fontSize: "var(--type-caption-size)",
                  }}
                >
                  <thead>
                    <tr className="border-b border-[var(--ui-divider)]">
                      {COLUMN_ENTRIES.map(([colKey, label]) => {
                        const alignRight = colKey !== "stock" && colKey !== "sector";
                        return (
                          <th
                            key={colKey}
                            scope="col"
                            style={{
                              textAlign: alignRight ? "right" : "left",
                              padding: "var(--space-2) var(--space-2)",
                              fontWeight: "var(--type-body-medium-weight)",
                              color: "var(--ui-text-muted)",
                              whiteSpace: "nowrap",
                            }}
                          >
                            {label}
                          </th>
                        );
                      })}
                    </tr>
                  </thead>
                  <tbody>
                    {visibleRows.map((row) => {
                      const changeText = formatPoints(row.change, { digits: 2 });
                      const changeTone = changeText.startsWith("+")
                        ? "pos"
                        : changeText.startsWith("-")
                          ? "neg"
                          : undefined;

                      return (
                        <tr
                          key={row.key}
                          data-testid="ex-track-row"
                          data-kind={row.kind}
                          {...(row.highlighted ? { "data-highlighted": "true" } : {})}
                          className="border-b border-[var(--ui-divider)] last:border-b-0"
                        >
                          <td
                            style={{
                              padding: "var(--space-2) var(--space-2)",
                              color: "var(--ui-text)",
                              fontWeight: "var(--type-body-medium-weight)",
                            }}
                          >
                            <div>{row.isin !== null ? (
                              <AppLink to={paths.explore.stock(row.isin)} className="text-[var(--ui-text)] focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:underline">
                                {row.name}
                              </AppLink>
                            ) : row.name}</div>
                            {row.highlighted && (
                              <div
                                data-testid="ex-track-big-move"
                                style={{
                                  fontSize: "var(--type-caption-size)",
                                  fontWeight: "var(--type-body-weight)",
                                  color: "var(--ui-text-muted)",
                                }}
                              >
                                {copy.bigMove}
                              </div>
                            )}
                          </td>
                          <td
                            style={{
                              padding: "var(--space-2) var(--space-2)",
                              color: "var(--ui-text-muted)",
                            }}
                          >
                            {row.sector}
                          </td>
                          <td
                            style={{
                              padding: "var(--space-2) var(--space-2)",
                              textAlign: "right",
                              color: "var(--ui-text)",
                              fontVariantNumeric: "tabular-nums",
                            }}
                          >
                            {formatPercent(row.weight, { digits: 2 })}
                          </td>
                          <td
                            style={{
                              padding: "var(--space-2) var(--space-2)",
                              textAlign: "right",
                              color: "var(--ui-text-muted)",
                              fontVariantNumeric: "tabular-nums",
                            }}
                          >
                            {formatPercent(row.previous, { digits: 2 })}
                          </td>
                          <td
                            {...(changeTone ? { "data-tone": changeTone } : {})}
                            style={{
                              padding: "var(--space-2) var(--space-2)",
                              textAlign: "right",
                              fontWeight: changeTone
                                ? "var(--type-h2-weight)"
                                : "var(--type-body-weight)",
                              color:
                                changeTone === "pos"
                                  ? "var(--pos-text)"
                                  : changeTone === "neg"
                                    ? "var(--neg-text)"
                                    : "var(--ui-text)",
                              fontVariantNumeric: "tabular-nums",
                            }}
                          >
                            {changeText}
                          </td>
                          <td
                            style={{
                              padding: "var(--space-2) var(--space-2)",
                              textAlign: "right",
                              color: "var(--ui-text)",
                              fontVariantNumeric: "tabular-nums",
                            }}
                          >
                            {formatCompactCount(row.shares)}
                          </td>
                          <td
                            style={{
                              padding: "var(--space-2) var(--space-2)",
                              textAlign: "right",
                            }}
                          >
                            <ChangeBadge kind={row.kind} wasName={row.was_name} />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {!showAll && readyChanges.rows.length > INITIAL_ROW_LIMIT && (
                <div>
                  <button
                    type="button"
                    data-testid="ex-track-show-all"
                    onClick={() => setShowAll(true)}
                    className="border border-[var(--ui-border)] focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
                    style={{
                      padding: "var(--space-2) var(--space-3)",
                      borderRadius: "var(--radius-sm)",
                      background: "var(--ui-card)",
                      color: "var(--ui-text)",
                      fontFamily: "var(--font-body)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-body-medium-weight)",
                      cursor: "pointer",
                    }}
                  >
                    {fill(copy.showAll, { n: readyChanges.rows.length })}
                  </button>
                </div>
              )}

              {(hasShortHistory || readyChanges.source === "history") && (
                <div style={{ display: "grid", gap: "var(--space-1)" }}>
                  {hasShortHistory && (
                    <p
                      data-testid="ex-track-history-from"
                      style={{
                        margin: 0,
                        fontSize: "var(--type-caption-size)",
                        color: "var(--ui-text-muted)",
                      }}
                    >
                      {fill(copy.historyFrom, { month: monthLabel(monthsData.history_from) })}
                    </p>
                  )}
                  {readyChanges.source === "history" && (
                    <p
                      data-testid="ex-track-source"
                      style={{
                        margin: 0,
                        fontSize: "var(--type-caption-size)",
                        color: "var(--ui-text-muted)",
                      }}
                    >
                      {copy.historySource}
                    </p>
                  )}
                </div>
              )}
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
                gap: "var(--space-2)",
              }}
            >
              {SUMMARY_KEYS.map((key) => (
                <div
                  key={key}
                  data-testid="ex-track-summary-item"
                  data-key={key}
                  className="border border-[var(--ui-border)]"
                  style={{
                    background: "var(--ui-elevated)",
                    borderRadius: "var(--radius-md)",
                    padding: "var(--space-3)",
                    display: "grid",
                    gap: "var(--space-1)",
                    alignContent: "start",
                  }}
                >
                  <div
                    style={{
                      fontSize: "var(--type-caption-size)",
                      color: "var(--ui-text-muted)",
                    }}
                  >
                    {copy.summary[key]}
                  </div>
                  <div
                    style={{
                      fontFamily: "var(--font-display)",
                      fontSize: "var(--type-data-large-size)",
                      fontWeight: "var(--type-data-large-weight)",
                      lineHeight: "var(--type-data-large-line-height)",
                      color: "var(--ui-text)",
                    }}
                  >
                    {renderSummaryValue(key, readyChanges)}
                  </div>
                  {key === "count" && readyChanges.counts.exited !== null && (
                    <div
                      data-testid="ex-track-summary-exited"
                      style={{
                        fontSize: "var(--type-caption-size)",
                        color: "var(--ui-text-muted)",
                      }}
                    >
                      {fill(copy.summaryExited, { n: readyChanges.counts.exited })}
                    </div>
                  )}
                  {key === "biggest" && readyChanges.summary.biggest_increase !== null && (
                    <div
                      style={{
                        fontSize: "var(--type-caption-size)",
                        color: "var(--pos-text)",
                      }}
                    >
                      {fill(copy.biggestDelta, {
                        delta: formatPoints(readyChanges.summary.biggest_increase.delta, {
                          digits: 2,
                        }),
                      })}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </>
        )
      )}
    </section>
  );
}
