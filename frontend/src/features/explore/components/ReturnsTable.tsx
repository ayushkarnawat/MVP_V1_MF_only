import { useCallback, useEffect, useId, useState, type CSSProperties } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatDate, formatPercent } from "@/lib/format";
import { getFundReturns } from "../api";
import {
  exploreCopy,
  exploreExpensesCopy,
  exploreGrowthReturnsCopy as copy,
  explorePerformanceCopy,
} from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import type { PerfUnavailable, ReturnsPeriod, ReturnsTable as ReturnsTableData } from "../types";
import type { ReturnsTableProps } from "./ReturnsTable.props";

const ROWS = ["fund", "benchmark", "category", "difference"] as const;
type RowKey = (typeof ROWS)[number];

type LoadState =
  | { status: "loading"; schemeId: string; data: null }
  | { status: "error"; schemeId: string; data: null }
  | { status: "ready"; schemeId: string; data: ReturnsTableData | PerfUnavailable };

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

const thLeftStyle: CSSProperties = {
  textAlign: "left",
  fontSize: "var(--type-caption-size)",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text-muted)",
  paddingBottom: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
  whiteSpace: "nowrap",
};

const thRightStyle: CSSProperties = {
  textAlign: "right",
  fontSize: "var(--type-caption-size)",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text-muted)",
  paddingBottom: "var(--space-2)",
  paddingLeft: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
  whiteSpace: "nowrap",
};

const tdLeftStyle: CSSProperties = {
  textAlign: "left",
  fontSize: "var(--type-caption-size)",
  fontWeight: "var(--type-body-weight)",
  color: "var(--ui-text)",
  paddingTop: "var(--space-2)",
  paddingBottom: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
  whiteSpace: "nowrap",
};

const tdLeftLastStyle: CSSProperties = {
  ...tdLeftStyle,
  borderBottom: "none",
};

const tdRightStyle: CSSProperties = {
  textAlign: "right",
  fontSize: "var(--type-caption-size)",
  color: "var(--ui-text)",
  fontVariantNumeric: "tabular-nums",
  paddingTop: "var(--space-2)",
  paddingBottom: "var(--space-2)",
  paddingLeft: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
  whiteSpace: "nowrap",
};

const tdRightLastStyle: CSSProperties = {
  ...tdRightStyle,
  borderBottom: "none",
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

function unavailableMessage(reason: string): string {
  return Object.hasOwn(explorePerformanceCopy.unavailable, reason)
    ? explorePerformanceCopy.unavailable[reason as keyof typeof explorePerformanceCopy.unavailable]
    : explorePerformanceCopy.categoryMedianMissing;
}

function formatCell(rowKey: RowKey, period: ReturnsPeriod): string {
  if (rowKey === "fund") return formatPercent(period.fund_pct, { digits: 1 });
  if (rowKey === "benchmark") return formatPercent(period.benchmark_pct, { digits: 1 });
  if (rowKey === "category") return formatPercent(period.category_pct, { digits: 1 });
  return formatPoints(period.difference_pts, { digits: 1 });
}

export function ReturnsTable({ schemeId }: ReturnsTableProps) {
  const headingId = useId();
  const [retryTick, setRetryTick] = useState(0);
  const [state, setState] = useState<LoadState>({ status: "loading", schemeId, data: null });

  const retry = useCallback(() => {
    setRetryTick((t) => t + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading", schemeId, data: null });

    getFundReturns(schemeId, controller.signal)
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
  }, [schemeId, retryTick]);

  const activeData = state.schemeId === schemeId ? state.data : null;
  const readyData = state.status === "ready" && activeData?.status === "ready" ? activeData : null;

  const subText =
    readyData !== null
      ? readyData.plan !== null
        ? fill(copy.returnsSub, {
            plan:
              readyData.plan === "direct"
                ? exploreCopy.variant.direct
                : exploreCopy.variant.regular,
            date: formatDate(readyData.end_date),
          })
        : fill(copy.returnsSubNoPlan, { date: formatDate(readyData.end_date) })
      : null;

  const categoryNoteText =
    readyData === null
      ? null
      : readyData.category_reason !== null
        ? exploreExpensesCopy.categoryReasons[readyData.category_reason]
        : readyData.category_pool_size !== null && readyData.category_as_of !== null
          ? fill(copy.categoryAsOf, {
              peers: readyData.category_pool_size,
              date: formatDate(readyData.category_as_of),
            })
          : null;

  return (
    <section data-testid="ex-perf-returns" aria-labelledby={headingId} style={cardStyle}>
      {state.status === "loading" && (
        <div data-testid="ex-perf-returns-loading">
          <SectionState status="loading" label={copy.returnsTitle}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "error" && (
        <div data-testid="ex-perf-returns-error">
          <SectionState status="error" label={copy.returnsTitle} onRetry={retry}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "ready" && activeData?.status === "unavailable" && (
        <p data-testid="ex-perf-returns-unavailable" style={unavailableTextStyle}>
          {unavailableMessage(activeData.reason)}
        </p>
      )}

      {readyData !== null && (
        <>
          <div style={headerRowStyle}>
            <h2 id={headingId} style={headingStyle}>
              {copy.returnsTitle}
            </h2>
            {subText !== null && <span style={captionStyle}>{subText}</span>}
          </div>

          <div style={{ overflowX: "auto" }}>
            <table
              aria-labelledby={headingId}
              style={{ width: "100%", borderCollapse: "collapse" }}
            >
              <thead>
                <tr>
                  <td style={thLeftStyle} />
                  {readyData.periods.map((period) => (
                    <th key={period.key} scope="col" style={thRightStyle}>
                      {copy.columnLabels[period.key]}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {ROWS.map((rowKey) => {
                  const isLast = rowKey === "difference";
                  return (
                    <tr key={rowKey} data-testid="ex-perf-returns-row" data-key={rowKey}>
                      <th scope="row" style={isLast ? tdLeftLastStyle : tdLeftStyle}>
                        {copy.rowLabels[rowKey]}
                      </th>
                      {readyData.periods.map((period) => (
                        <td
                          key={period.key}
                          data-testid="ex-perf-returns-cell"
                          data-key={period.key}
                          style={isLast ? tdRightLastStyle : tdRightStyle}
                        >
                          {formatCell(rowKey, period)}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <p data-testid="ex-perf-returns-note" style={captionStyle}>
            {copy.returnsNote}
          </p>

          {categoryNoteText !== null && (
            <p data-testid="ex-perf-returns-category-note" style={captionStyle}>
              {categoryNoteText}
            </p>
          )}

          {readyData.benchmark.status === "unavailable" && (
            <p data-testid="ex-perf-returns-benchmark-note" style={captionStyle}>
              {explorePerformanceCopy.benchmarkReasons[readyData.benchmark.reason]}
            </p>
          )}
        </>
      )}
    </section>
  );
}
