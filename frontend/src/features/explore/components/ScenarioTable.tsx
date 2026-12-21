import { useCallback, useEffect, useState } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatDate, formatPercent } from "@/lib/format";
import { getFundScenarios } from "../api";
import { exploreScenarioCopy as copy } from "../exploreCopy";
import type { ScenarioResult, ScenarioRow } from "../types";
import type { ScenarioTableProps } from "./ScenarioTable.props";

type LoadState =
  | { status: "loading"; data: null }
  | { status: "error"; data: null }
  | { status: "ready"; data: ScenarioResult };

function formatPeriod(row: ScenarioRow): string | null {
  if (!row.start_date) return null;
  const start = formatDate(row.start_date);
  if (row.is_ongoing || !row.end_date) {
    return copy.ongoingFrom.replace("{start}", start);
  }
  return copy.period
    .replace("{start}", start)
    .replace("{end}", formatDate(row.end_date));
}

function proxyNote(proxyBasis: string | null): string {
  if (proxyBasis) {
    const colonIndex = proxyBasis.indexOf(":");
    if (colonIndex !== -1) {
      const kind = proxyBasis.slice(0, colonIndex);
      const group = proxyBasis.slice(colonIndex + 1);
      if ((kind === "category_average" || kind === "asset_class_average") && group.length > 0) {
        return copy.estimatedFrom.replace("{group}", group);
      }
    }
  }
  return copy.estimatedGeneric;
}

function rowNote(row: ScenarioRow): string | null {
  if (row.status === "estimated") {
    return proxyNote(row.proxy_basis);
  }
  if (row.status === "unavailable") {
    return row.reason === "fund_not_existing" ? copy.notExisting : copy.noData;
  }
  return null;
}

export function ScenarioTable({ schemeId }: ScenarioTableProps) {
  const [state, setState] = useState<LoadState>({ status: "loading", data: null });
  const [retryTick, setRetryTick] = useState(0);

  const retry = useCallback(() => {
    setRetryTick((t) => t + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading", data: null });

    getFundScenarios(schemeId, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          // A reply with no rows list (a stub or an unexpected shape) is a failed load, not a crash.
          setState(
            Array.isArray(data?.rows)
              ? { status: "ready", data }
              : { status: "error", data: null },
          );
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setState({ status: "error", data: null });
        }
      });

    return () => {
      controller.abort();
    };
  }, [schemeId, retryTick]);

  if (state.status === "ready" && state.data.rows.length === 0) {
    return null;
  }

  return (
    <section
      data-testid="ex-scen-block"
      style={{
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      {state.status === "loading" && (
        <div data-testid="ex-scen-loading">
          <SectionState status="loading" label={copy.title}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "error" && (
        <div data-testid="ex-scen-error">
          <SectionState status="error" label={copy.title} onRetry={retry}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "ready" && (
        <>
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "baseline",
              justifyContent: "space-between",
              gap: "var(--space-2)",
            }}
          >
            <h3
              data-testid="ex-scen-title"
              style={{
                margin: 0,
                fontFamily: "var(--type-h2-font)",
                fontSize: "var(--type-body-size)",
                fontWeight: "var(--type-h2-weight)",
                color: "var(--ui-text)",
              }}
            >
              {copy.title}
            </h3>
            {state.data.computed_at !== null && (
              <span
                data-testid="ex-scen-sub"
                style={{
                  fontSize: "var(--type-caption-size)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {copy.storedOn.replace("{date}", formatDate(state.data.computed_at))}
              </span>
            )}
          </div>

          <div style={{ overflowX: "auto" }}>
            <table
              data-testid="ex-scen-table"
              aria-label={copy.title}
              style={{
                width: "100%",
                borderCollapse: "collapse",
              }}
            >
              <thead>
                <tr>
                  <th
                    scope="col"
                    style={{
                      textAlign: "left",
                      padding: "var(--space-2) var(--space-3) var(--space-2) 0",
                      borderBottom: "1px solid var(--ui-divider)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-body-medium-weight)",
                      color: "var(--ui-text-muted)",
                    }}
                  >
                    {copy.colScenario}
                  </th>
                  <th
                    scope="col"
                    style={{
                      textAlign: "right",
                      padding: "var(--space-2) 0",
                      borderBottom: "1px solid var(--ui-divider)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-body-medium-weight)",
                      color: "var(--ui-text-muted)",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {copy.colReturn}
                  </th>
                </tr>
              </thead>
              <tbody>
                {state.data.rows.map((row) => {
                  const period = formatPeriod(row);
                  const note = rowNote(row);
                  const figure =
                    row.status === "unavailable" || row.pct === null
                      ? "—"
                      : formatPercent(row.pct, { digits: 2, signed: true });

                  return (
                    <tr
                      key={row.scenario_id}
                      data-testid="ex-scen-row"
                      data-status={row.status}
                    >
                      <td
                        style={{
                          padding: "var(--space-3) var(--space-3) var(--space-3) 0",
                          borderBottom: "1px solid var(--ui-divider)",
                          verticalAlign: "top",
                        }}
                      >
                        <div
                          style={{
                            display: "flex",
                            flexWrap: "wrap",
                            alignItems: "center",
                            gap: "var(--space-2)",
                          }}
                        >
                          <span
                            data-testid="ex-scen-name"
                            style={{
                              fontSize: "var(--type-body-size)",
                              fontWeight: "var(--type-body-medium-weight)",
                              color: "var(--ui-text)",
                            }}
                          >
                            {row.name}
                          </span>
                          {row.status === "estimated" && (
                            <span
                              data-testid="ex-scen-chip-estimate"
                              style={{
                                display: "inline-flex",
                                alignItems: "center",
                                padding: "var(--space-1) var(--space-2)",
                                borderRadius: "999px",
                                background: "var(--warn-bg)",
                                color: "var(--warn-text)",
                                border: "1px solid var(--warn-border)",
                                fontSize: "var(--type-caption-size)",
                                fontWeight: "var(--type-h2-weight)",
                                lineHeight: 1,
                              }}
                            >
                              {copy.estimateChip}
                            </span>
                          )}
                        </div>
                        {period !== null && (
                          <div
                            data-testid="ex-scen-period"
                            style={{
                              marginTop: "var(--space-1)",
                              fontSize: "var(--type-caption-size)",
                              lineHeight: "var(--type-caption-line-height)",
                              color: "var(--ui-text-muted)",
                            }}
                          >
                            {period}
                          </div>
                        )}
                        {note !== null && (
                          <div
                            data-testid="ex-scen-note"
                            style={{
                              marginTop: "var(--space-1)",
                              fontSize: "var(--type-caption-size)",
                              lineHeight: "var(--type-caption-line-height)",
                              color: "var(--ui-text-muted)",
                            }}
                          >
                            {note}
                          </div>
                        )}
                      </td>
                      <td
                        data-testid="ex-scen-value"
                        style={{
                          padding: "var(--space-3) 0",
                          borderBottom: "1px solid var(--ui-divider)",
                          textAlign: "right",
                          verticalAlign: "top",
                          whiteSpace: "nowrap",
                          fontFamily: "var(--type-data-font)",
                          fontSize: "var(--type-data-size)",
                          fontWeight: "var(--type-data-weight)",
                          fontVariantNumeric: "tabular-nums",
                        }}
                      >
                        {figure}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <p
            data-testid="ex-scen-footnote"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.footnote}
          </p>
        </>
      )}
    </section>
  );
}
