import type { CSSProperties } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { useFundSection } from "@/features/individual-fund/useFundSection";
import { formatPercent } from "@/lib/format";
import { getFundRisk } from "../api";
import { exploreCopy, exploreRiskCopy as copy } from "../exploreCopy";
import { formatRatio } from "../exploreFormat";
import type { Metric, RiskSection } from "../types";
import type { RiskTableProps } from "./RiskTable.props";
import { TermTip } from "./TermTip";
import { ValuationCard } from "./ValuationCard";

const captionMutedStyle: CSSProperties = {
  margin: 0,
  fontSize: "var(--type-caption-size)",
  lineHeight: "var(--type-caption-line-height)",
  color: "var(--ui-text-muted)",
};

const thLeftStyle: CSSProperties = {
  textAlign: "left",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text-muted)",
  paddingBottom: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

const thRightStyle: CSSProperties = {
  textAlign: "right",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text-muted)",
  paddingBottom: "var(--space-2)",
  paddingLeft: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

const tdLeftStyle: CSSProperties = {
  textAlign: "left",
  color: "var(--ui-text)",
  paddingTop: "var(--space-2)",
  paddingBottom: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

const tdRightStyle: CSSProperties = {
  textAlign: "right",
  color: "var(--ui-text)",
  fontVariantNumeric: "tabular-nums",
  paddingTop: "var(--space-2)",
  paddingBottom: "var(--space-2)",
  paddingLeft: "var(--space-2)",
  borderBottom: "1px solid var(--ui-divider)",
};

function formatMetricValue(metric: Pick<Metric, "key" | "unit" | "value">): string {
  if (metric.value === null) return "—";
  if (metric.unit === "ratio") return formatRatio(metric.value);
  return formatPercent(metric.value, {
    digits: metric.key === "up_capture" || metric.key === "down_capture" ? 0 : 1,
  });
}

function renderPlacementOrReason(metric: Metric, rankVisible: boolean) {
  if (metric.value === null) {
    if (metric.reason === null) return null;
    return (
      <span data-testid="ex-risk-metric-reason" style={captionMutedStyle}>
        {copy.metricReasons[metric.reason]}
      </span>
    );
  }
  if (!rankVisible) {
    return null;
  }
  if (metric.better === "none" && metric.category_median !== null) {
    return (
      <span data-testid="ex-risk-metric-placement" style={captionMutedStyle}>
        {copy.placementMedian.replace("{median}", formatRatio(metric.category_median))}
      </span>
    );
  }
  if (metric.placement !== null) {
    return (
      <span data-testid="ex-risk-metric-placement" style={captionMutedStyle}>
        {copy.placementBetter.replace(
          "{pct}",
          formatPercent(metric.placement.pct, { digits: 0 }),
        )}
      </span>
    );
  }
  if (metric.placement_reason !== null) {
    return (
      <span data-testid="ex-risk-metric-placement" style={captionMutedStyle}>
        {copy.placementReasons[metric.placement_reason]}
      </span>
    );
  }
  return null;
}

function findSelfMetric(
  metrics: Metric[],
  key: "volatility_3y" | "sharpe_3y" | "max_drawdown_3y",
): string {
  const metric = metrics.find((entry) => entry.key === key);
  return metric ? formatMetricValue(metric) : "—";
}

export function RiskTable({ schemeId, planLabel }: RiskTableProps) {
  const section = useFundSection<RiskSection>(
    (signal) => getFundRisk(schemeId, signal),
    [schemeId],
  );

  const unavailableText =
    section.status === "unavailable" && section.reason
      ? (copy.unavailable[section.reason as keyof typeof copy.unavailable] ??
          copy.unavailable.metrics_not_ready)
      : undefined;

  return (
    <div
      data-testid="ex-risk-card"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        fontFamily: "var(--font-body)",
      }}
    >
      {section.status === "loading" && (
        <div data-testid="ex-risk-loading">
          <SectionState status="loading" label={exploreCopy.tabs.risk}>
            {null}
          </SectionState>
        </div>
      )}

      {section.status === "error" && (
        <div data-testid="ex-risk-error">
          <SectionState
            status="error"
            label={exploreCopy.tabs.risk}
            onRetry={section.retry}
          >
            {null}
          </SectionState>
        </div>
      )}

      {section.status === "unavailable" && unavailableText && (
        <p data-testid="ex-risk-unavailable" style={captionMutedStyle}>
          {unavailableText}
        </p>
      )}

      {section.status === "ready" && section.data && (
        <>
          {(section.data.idcw_growth_twin ||
            section.data.window.state === "provisional" ||
            section.data.peers.flag !== "none") && (
            <div style={{ display: "grid", gap: "var(--space-1)" }}>
              {section.data.idcw_growth_twin && (
                <p data-testid="ex-risk-twin" style={captionMutedStyle}>
                  {copy.growthTwin}
                </p>
              )}
              {section.data.window.state === "provisional" && (
                <p data-testid="ex-risk-provisional" style={captionMutedStyle}>
                  {copy.provisional
                    .replace("{used}", String(section.data.window.months_used))
                    .replace("{months}", String(section.data.window.months))}
                </p>
              )}
              {section.data.peers.flag === "small_peer_group" && (
                <p data-testid="ex-risk-small-group" style={captionMutedStyle}>
                  {copy.smallPeerGroup.replace("{n}", String(section.data.peers.ranked))}
                </p>
              )}
              {section.data.peers.flag === "not_ranked" && (
                <p data-testid="ex-risk-small-group" style={captionMutedStyle}>
                  {copy.notRanked}
                </p>
              )}
            </div>
          )}

          <div
            className="grid grid-cols-2 md:grid-cols-3"
            style={{ display: "grid", gap: "var(--space-2)" }}
          >
            {section.data.metrics.map((metric) => (
              <div
                key={metric.key}
                data-testid="ex-risk-metric"
                data-key={metric.key}
                style={{
                  border: "1px solid var(--ui-divider)",
                  borderRadius: "var(--radius-md)",
                  padding: "var(--space-3)",
                  display: "grid",
                  gap: "var(--space-1)",
                  alignContent: "start",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "var(--space-1)",
                  }}
                >
                  <span style={captionMutedStyle}>
                    {copy.metricLabels[metric.key]}
                  </span>
                  <TermTip
                    term={metric.key}
                    label={copy.metricLabels[metric.key]}
                  />
                </div>
                <b
                  data-testid="ex-risk-metric-value"
                  style={{
                    fontFamily: "var(--type-data-large-font)",
                    fontSize: "var(--type-data-large-size)",
                    fontWeight: "var(--type-data-large-weight)",
                    lineHeight: "var(--type-data-large-line-height)",
                    color: "var(--ui-text)",
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {formatMetricValue(metric)}
                </b>
                <span data-testid="ex-risk-metric-hint" style={captionMutedStyle}>
                  {copy.metricHints[metric.key]}
                </span>
                {renderPlacementOrReason(metric, section.data?.peers.flag !== "not_ranked")}
              </div>
            ))}
          </div>

          <div
            className="grid grid-cols-1 lg:grid-cols-2"
            style={{ display: "grid", gap: "var(--space-3)" }}
          >
            <ValuationCard valuation={section.data.valuation} />

            <section
              style={{
                background: "var(--ui-elevated)",
                border: "1px solid var(--ui-border)",
                borderRadius: "var(--radius-lg)",
                padding: "var(--space-4)",
                display: "grid",
                gap: "var(--space-3)",
                alignContent: "start",
                fontFamily: "var(--font-body)",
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
                <h2
                  style={{
                    margin: 0,
                    fontFamily: "var(--type-h2-font)",
                    fontSize: "var(--type-body-size)",
                    fontWeight: "var(--type-h2-weight)",
                    color: "var(--ui-text)",
                  }}
                >
                  {copy.peersTitle}
                </h2>
                <span style={captionMutedStyle}>
                  {planLabel
                    ? copy.peersSub.replace("{plan}", planLabel)
                    : copy.peersSubNoPlan}
                </span>
              </div>

              <div style={{ overflowX: "auto" }}>
                <table
                  data-testid="ex-risk-peers"
                  style={{
                    width: "100%",
                    borderCollapse: "collapse",
                    fontSize: "var(--type-caption-size)",
                    lineHeight: "var(--type-caption-line-height)",
                  }}
                >
                  <thead>
                    <tr>
                      <th scope="col" style={thLeftStyle}>
                        {copy.peersColumns.fund}
                      </th>
                      <th scope="col" style={thRightStyle}>
                        {copy.peersColumns.sd}
                      </th>
                      <th scope="col" style={thRightStyle}>
                        {copy.peersColumns.sharpe}
                      </th>
                      <th scope="col" style={thRightStyle}>
                        {copy.peersColumns.maxDd}
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr data-testid="ex-risk-peer-row" data-self="true">
                      <td style={tdLeftStyle}>{copy.thisFund}</td>
                      <td style={tdRightStyle}>
                        {findSelfMetric(section.data.metrics, "volatility_3y")}
                      </td>
                      <td style={tdRightStyle}>
                        {findSelfMetric(section.data.metrics, "sharpe_3y")}
                      </td>
                      <td style={tdRightStyle}>
                        {findSelfMetric(section.data.metrics, "max_drawdown_3y")}
                      </td>
                    </tr>
                    {section.data.against_peers.map((peer) => (
                      <tr key={peer.scheme_id} data-testid="ex-risk-peer-row">
                        <td style={tdLeftStyle}>{peer.name}</td>
                        <td style={tdRightStyle}>
                          {formatPercent(peer.volatility_3y, { digits: 1 })}
                        </td>
                        <td style={tdRightStyle}>
                          {formatRatio(peer.sharpe_3y)}
                        </td>
                        <td style={tdRightStyle}>
                          {formatPercent(peer.max_drawdown_3y, { digits: 1 })}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
