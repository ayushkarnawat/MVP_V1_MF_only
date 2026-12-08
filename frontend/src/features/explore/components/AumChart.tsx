import { useCallback, useEffect, useState, type CSSProperties } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatPercent } from "@/lib/format";
import { getAumFlows } from "../api";
import { exploreAumFlowsCopy as copy } from "../exploreCopy";
import { DASH, formatCroreFromRupees } from "../exploreFormat";
import type { AumFlows, AumFlowsUnavailable } from "../types";
import type { AumChartProps } from "./AumChart.props";
import { FlowsChart } from "./FlowsChart";
import { monthLabel } from "./MonthPicker";
import { TermTip } from "./TermTip";

type LoadState =
  | { status: "loading"; data: null }
  | { status: "error"; data: null }
  | { status: "ready"; data: AumFlows | AumFlowsUnavailable };

const cardStyle: CSSProperties = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  display: "grid",
  gap: "var(--space-3)",
  fontFamily: "var(--font-body)",
  color: "var(--ui-text)",
};

const tileStyle: CSSProperties = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-md)",
  padding: "var(--space-3)",
  display: "grid",
  gap: "var(--space-1)",
  alignContent: "start",
};

const captionMutedStyle: CSSProperties = {
  margin: 0,
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

const tileValueStyle: CSSProperties = {
  fontFamily: "var(--font-display)",
  fontSize: "var(--type-data-large-size)",
  fontWeight: "var(--type-data-large-weight)",
  lineHeight: "var(--type-data-large-line-height)",
  color: "var(--ui-text)",
  fontVariantNumeric: "tabular-nums",
};

const headingStyle: CSSProperties = {
  margin: 0,
  fontFamily: "var(--font-display)",
  fontSize: "var(--type-h2-size)",
  fontWeight: "var(--type-h2-weight)",
  lineHeight: "var(--type-h2-line-height)",
  color: "var(--ui-text)",
};

const thLeftStyle: CSSProperties = {
  textAlign: "left",
  fontSize: "var(--type-caption-size)",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text-muted)",
  paddingBottom: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

const thRightStyle: CSSProperties = {
  textAlign: "right",
  fontSize: "var(--type-caption-size)",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text-muted)",
  paddingBottom: "var(--space-2)",
  paddingLeft: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

const tdLeftStyle: CSSProperties = {
  textAlign: "left",
  fontSize: "var(--type-caption-size)",
  color: "var(--ui-text)",
  paddingTop: "var(--space-2)",
  paddingBottom: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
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
};

function toneOf(text: string): "pos" | "neg" | undefined {
  if (text.startsWith("+")) return "pos";
  if (text.startsWith("-")) return "neg";
  return undefined;
}

function toneColor(tone: "pos" | "neg" | undefined): string {
  if (tone === "pos") return "var(--pos-text)";
  if (tone === "neg") return "var(--neg-text)";
  return "var(--ui-text)";
}

export function AumChart({ schemeId }: AumChartProps) {
  const [state, setState] = useState<LoadState>({ status: "loading", data: null });
  const [retryTick, setRetryTick] = useState(0);

  const retry = useCallback(() => {
    setRetryTick((t) => t + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading", data: null });

    getAumFlows(schemeId, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setState({ status: "ready", data });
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

  const data = state.status === "ready" ? state.data : null;

  return (
    <div
      data-testid="ex-aum-card"
      style={{
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--font-body)",
      }}
    >
      {state.status === "loading" && (
        <div data-testid="ex-aum-loading">
          <SectionState status="loading" label={copy.tableTitle}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "error" && (
        <div data-testid="ex-aum-error">
          <SectionState status="error" label={copy.tableTitle} onRetry={retry}>
            {null}
          </SectionState>
        </div>
      )}

      {data !== null && data.status === "unavailable" && (
        <p data-testid="ex-aum-unavailable" style={captionMutedStyle}>
          {copy.unavailable}
        </p>
      )}

      {data !== null && data.status === "ready" && (
        <>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(calc(var(--space-16) * 3), 1fr))",
              gap: "var(--space-2)",
            }}
          >
            <div data-testid="ex-aum-tile" data-key="latest" style={tileStyle}>
              <span
                style={{
                  ...captionMutedStyle,
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "var(--space-1)",
                }}
              >
                {copy.tileLatest}
                <TermTip term="aum" label={copy.tileLatest} />
              </span>
              <span data-testid="ex-aum-tile-value" style={tileValueStyle}>
                {copy.crore.replace("{value}", formatCroreFromRupees(data.latest.aum))}
              </span>
              {data.basis === "amfi_quarterly" && (
                <span data-testid="ex-aum-tile-note" style={captionMutedStyle}>
                  {copy.averageOf.replace("{month}", monthLabel(data.latest.period))}
                </span>
              )}
            </div>

            <div data-testid="ex-aum-tile" data-key="growth" style={tileStyle}>
              <span style={captionMutedStyle}>{copy.tileGrowth}</span>
              {(() => {
                const growthText = formatPercent(data.growth_1y_pct.value, {
                  digits: 0,
                  signed: true,
                });
                const tone = toneOf(growthText);
                return (
                  <span
                    data-testid="ex-aum-tile-value"
                    data-tone={tone}
                    style={{ ...tileValueStyle, color: toneColor(tone) }}
                  >
                    {growthText}
                  </span>
                );
              })()}
              {data.growth_1y_pct.value === null && (
                <span data-testid="ex-aum-tile-note" style={captionMutedStyle}>
                  {copy.growthShort}
                </span>
              )}
            </div>

            <div data-testid="ex-aum-tile" data-key="highest" style={tileStyle}>
              <span style={captionMutedStyle}>{copy.tileHighest}</span>
              <span data-testid="ex-aum-tile-value" style={tileValueStyle}>
                {monthLabel(data.highest.period)}
              </span>
            </div>

            <div data-testid="ex-aum-tile" data-key="outflow" style={tileStyle}>
              <span style={captionMutedStyle}>{copy.tileOutflow}</span>
              {data.biggest_outflow !== null ? (
                <>
                  <span data-testid="ex-aum-tile-value" style={tileValueStyle}>
                    {monthLabel(data.biggest_outflow.period)}
                  </span>
                  <span
                    data-testid="ex-aum-estimate"
                    style={{
                      ...captionMutedStyle,
                      display: "inline-block",
                      width: "fit-content",
                      padding: "0 var(--space-1)",
                      borderRadius: "var(--radius-sm)",
                      background: "var(--ui-card)",
                    }}
                  >
                    {copy.estimated}
                  </span>
                </>
              ) : (
                <>
                  <span data-testid="ex-aum-tile-value" style={tileValueStyle}>
                    {DASH}
                  </span>
                  <span data-testid="ex-aum-tile-note" style={captionMutedStyle}>
                    {copy.noOutflow}
                  </span>
                </>
              )}
            </div>
          </div>

          <FlowsChart series={data.series} basis={data.basis} />

          <div style={cardStyle}>
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                alignItems: "baseline",
                justifyContent: "space-between",
                gap: "var(--space-2)",
              }}
            >
              <h3 style={headingStyle}>{copy.tableTitle}</h3>
              <span style={captionMutedStyle}>{copy.tableSub[data.basis]}</span>
            </div>

            <div style={{ overflowX: "auto" }}>
              <table
                data-testid="ex-aum-table"
                aria-label={copy.tableTitle}
                style={{ width: "100%", borderCollapse: "collapse" }}
              >
                <thead>
                  <tr>
                    <th scope="col" style={thLeftStyle}>
                      {copy.columns.period[data.basis]}
                    </th>
                    <th scope="col" style={thRightStyle}>
                      {copy.columns.aum}
                    </th>
                    <th scope="col" style={thRightStyle}>
                      {copy.columns.change}
                    </th>
                    <th scope="col" style={thRightStyle}>
                      {copy.columns.growth}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {[...data.series].reverse().map((point) => {
                    const changeText = formatCroreFromRupees(point.change, { signed: true });
                    const changeTone = toneOf(changeText);
                    const growthText = formatPercent(point.growth_pct, {
                      digits: 1,
                      signed: true,
                    });
                    const growthTone = toneOf(growthText);

                    return (
                      <tr key={point.period} data-testid="ex-aum-row" data-period={point.period}>
                        <td style={tdLeftStyle}>{monthLabel(point.period)}</td>
                        <td style={tdRightStyle}>{formatCroreFromRupees(point.aum)}</td>
                        <td
                          data-tone={changeTone}
                          style={{ ...tdRightStyle, color: toneColor(changeTone) }}
                        >
                          {changeText}
                        </td>
                        <td
                          data-tone={growthTone}
                          style={{ ...tdRightStyle, color: toneColor(growthTone) }}
                        >
                          {growthText}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
