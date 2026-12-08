import { useEffect, useState } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { formatPercent } from "@/lib/format";
import { getFundSectors } from "../api";
import { exploreAllocationCopy as copy } from "../exploreCopy";
import { formatPoints } from "../exploreFormat";
import type { SectorHistory, SectorHistoryUnavailable, SectorMonths } from "../types";
import type { AllocationCardProps } from "./AllocationCard.props";
import { monthLabel } from "./MonthPicker";
import { SectionUnavailable } from "./SectionUnavailable";
import { SectorRotation } from "./SectorRotation";

const ASSET_KEYS = ["equity", "debt", "cash", "other"] as const;
const CAP_KEYS = ["large", "mid", "small", "other"] as const;

const ASSET_STYLES: Record<(typeof ASSET_KEYS)[number], { background: string; opacity?: number }> = {
  equity: { background: "var(--pos)" },
  debt: { background: "var(--c3)" },
  cash: { background: "var(--ui-text-muted)", opacity: 0.8 },
  other: { background: "var(--c5)" },
};

const CAP_STYLES: Record<(typeof CAP_KEYS)[number], { background: string; opacity?: number }> = {
  large: { background: "var(--c2)" },
  mid: { background: "var(--c3)" },
  small: { background: "var(--c6)" },
  other: { background: "var(--ui-text-muted)", opacity: 0.8 },
};

function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
}

function isPositiveDecimal(value: string): boolean {
  const trimmed = value.trim();
  return trimmed.length > 0 && !trimmed.startsWith("-") && !/^\+?0+(?:\.0+)?$/.test(trimmed);
}

const cardStyle: React.CSSProperties = {
  margin: 0,
  background: "var(--ui-elevated)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  fontFamily: "var(--font-body)",
  color: "var(--ui-text)",
  display: "flex",
  flexDirection: "column",
  gap: "var(--space-3)",
};

const headingStyle: React.CSSProperties = {
  margin: 0,
  fontFamily: "var(--font-display)",
  fontSize: "var(--type-h2-size)",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text)",
};

type FetchState =
  | { status: "loading"; data: null }
  | { status: "ready"; data: SectorHistory | SectorHistoryUnavailable }
  | { status: "error"; data: null };

export function AllocationCard({ schemeId }: AllocationCardProps) {
  const [prevSchemeId, setPrevSchemeId] = useState(schemeId);
  const [months, setMonths] = useState<SectorMonths>(12);
  const [retryCount, setRetryCount] = useState(0);
  const [fetchState, setFetchState] = useState<FetchState>({ status: "loading", data: null });

  if (schemeId !== prevSchemeId) {
    setPrevSchemeId(schemeId);
    setMonths(12);
    setFetchState({ status: "loading", data: null });
  }

  useEffect(() => {
    const controller = new AbortController();
    getFundSectors(schemeId, months, controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) {
          setFetchState({ status: "ready", data: result });
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setFetchState({ status: "error", data: null });
        }
      });
    return () => controller.abort();
  }, [schemeId, months, retryCount]);

  const handleRetry = () => {
    setFetchState({ status: "loading", data: null });
    setRetryCount((c) => c + 1);
  };

  const renderBody = () => {
    if (fetchState.status === "loading") {
      return (
        <div data-testid="ex-sector-loading">
          <SectionState status="loading" label={copy.assetTitle}>
            {null}
          </SectionState>
        </div>
      );
    }

    if (fetchState.status === "error") {
      return (
        <div data-testid="ex-sector-error">
          <SectionState status="error" label={copy.assetTitle} onRetry={handleRetry}>
            {null}
          </SectionState>
        </div>
      );
    }

    const payload = fetchState.data;
    // A ready payload with no months cannot draw the mix; show unavailable instead of crashing on the missing latest month.
    if (payload.status === "unavailable" || payload.months.length === 0) {
      return (
        <div data-testid="ex-sector-unavailable">
          <SectionUnavailable title={copy.assetTitle} />
        </div>
      );
    }

    const latest = payload.months[payload.months.length - 1];
    const assetItems = ASSET_KEYS.filter((key) => isPositiveDecimal(latest.asset_mix[key]));
    const capItems = CAP_KEYS.filter((key) => isPositiveDecimal(latest.market_cap[key]));
    const mixPoints = payload.months.slice(-6);

    const vsScaleMax =
      payload.vs_category.status === "ready"
        ? Math.max(
            5,
            Math.ceil(
              Math.max(
                0,
                ...payload.vs_category.sectors.flatMap((row) => [
                  Number(row.weight),
                  Number(row.category_average),
                ]),
              ) / 5,
            ) * 5,
          )
        : 100;

    return (
      <div style={{ display: "grid", gap: "var(--space-3)" }}>
        <div className="grid grid-cols-1 lg:grid-cols-2" style={{ gap: "var(--space-3)" }}>
          <div className="border border-[var(--ui-border)]" style={cardStyle}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: "var(--space-2)" }}>
              <h3 style={headingStyle}>{copy.assetTitle}</h3>
              <span style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
                {monthLabel(latest.month)}
              </span>
            </div>

            <div
              aria-hidden="true"
              style={{
                display: "flex",
                gap: "calc(var(--space-1) / 2)",
                height: "calc(var(--space-2) + var(--space-1) / 2)",
                borderRadius: "999px",
                overflow: "hidden",
              }}
            >
              {assetItems.map((key) => (
                <span
                  key={key}
                  style={{
                    width: `${latest.asset_mix[key]}%`,
                    height: "100%",
                    ...ASSET_STYLES[key],
                  }}
                />
              ))}
            </div>

            <div style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-3)" }}>
              {assetItems.map((key) => (
                <span
                  key={key}
                  data-testid="ex-sector-asset-item"
                  data-key={key}
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "var(--space-1)",
                    fontSize: "var(--type-caption-size)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  <span
                    aria-hidden="true"
                    style={{
                      width: "var(--space-2)",
                      height: "var(--space-2)",
                      borderRadius: "999px",
                      ...ASSET_STYLES[key],
                    }}
                  />
                  {fill(copy.assetLabels[key], { pct: formatPercent(latest.asset_mix[key], { digits: 0 }) })}
                </span>
              ))}
            </div>

            <h4
              style={{
                margin: 0,
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-h2-weight)",
                color: "var(--ui-text)",
              }}
            >
              {copy.capTitle}
            </h4>

            <div
              aria-hidden="true"
              style={{
                display: "flex",
                gap: "calc(var(--space-1) / 2)",
                height: "calc(var(--space-2) + var(--space-1) / 2)",
                borderRadius: "999px",
                overflow: "hidden",
              }}
            >
              {capItems.map((key) => (
                <span
                  key={key}
                  style={{
                    width: `${latest.market_cap[key]}%`,
                    height: "100%",
                    ...CAP_STYLES[key],
                  }}
                />
              ))}
            </div>

            <div style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-3)" }}>
              {capItems.map((key) => (
                <span
                  key={key}
                  data-testid="ex-sector-cap-item"
                  data-key={key}
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "var(--space-1)",
                    fontSize: "var(--type-caption-size)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  <span
                    aria-hidden="true"
                    style={{
                      width: "var(--space-2)",
                      height: "var(--space-2)",
                      borderRadius: "999px",
                      ...CAP_STYLES[key],
                    }}
                  />
                  {fill(copy.capLabels[key], { pct: formatPercent(latest.market_cap[key], { digits: 0 }) })}
                </span>
              ))}
            </div>
          </div>

          <figure
            data-testid="ex-sector-mix"
            className="border border-[var(--ui-border)]"
            style={cardStyle}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: "var(--space-2)", flexWrap: "wrap" }}>
              <h3 style={headingStyle}>{copy.mixTitle}</h3>
              <span style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
                {payload.limited
                  ? fill(copy.mixSubLimited, { n: mixPoints.length })
                  : fill(copy.mixSub, { n: mixPoints.length })}
              </span>
            </div>

            <div
              role="img"
              aria-label={copy.mixChartName}
              style={{
                display: "flex",
                alignItems: "flex-end",
                gap: "var(--space-1)",
                height: "calc(var(--space-16) * 2.5)",
                borderBottom: "1px solid var(--ui-divider)",
              }}
            >
              {mixPoints.map((point) => (
                <div
                  key={point.month}
                  data-testid="ex-sector-mix-point"
                  data-month={point.month}
                  style={{
                    flex: 1,
                    height: "100%",
                    display: "flex",
                    alignItems: "flex-end",
                  }}
                >
                  <div
                    style={{
                      width: "100%",
                      height: `${point.market_cap.large}%`,
                      background: "var(--c2)",
                      borderRadius: "calc(var(--space-1) / 2) calc(var(--space-1) / 2) 0 0",
                    }}
                  />
                </div>
              ))}
            </div>

            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "var(--space-2)" }}>
              <figcaption style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
                {mixPoints.length > 0
                  ? fill(copy.mixCaption, {
                      from: monthLabel(mixPoints[0].month),
                      to: monthLabel(mixPoints[mixPoints.length - 1].month),
                    })
                  : ""}
              </figcaption>
              {payload.limited && payload.history_from !== null && (
                <p
                  data-testid="ex-sector-history-from"
                  style={{
                    margin: 0,
                    fontSize: "var(--type-caption-size)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  {fill(copy.historyFrom, { month: monthLabel(payload.history_from) })}
                </p>
              )}
            </div>
          </figure>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-[1fr_1.3fr]" style={{ gap: "var(--space-3)" }}>
          {payload.vs_category.status === "ready" ? (
            <figure
              data-testid="ex-sector-vs"
              className="border border-[var(--ui-border)]"
              style={cardStyle}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: "var(--space-2)", flexWrap: "wrap" }}>
                <h3 style={headingStyle}>{copy.vsTitle}</h3>
                <span style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
                  {copy.vsLegend}
                </span>
              </div>

              <div
                role="img"
                aria-label={copy.vsChartName}
                style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}
              >
                {payload.vs_category.sectors.map((row) => {
                  const pts = formatPoints(row.difference, { digits: 1 });
                  const tone = pts.startsWith("+") ? "pos" : pts.startsWith("-") ? "neg" : undefined;
                  const fillWidth = `${(Number(row.weight) / vsScaleMax) * 100}%`;
                  const tickLeft = `${(Number(row.category_average) / vsScaleMax) * 100}%`;

                  return (
                    <div
                      key={row.sector}
                      data-testid="ex-sector-vs-row"
                      data-sector={row.sector}
                      style={{
                        display: "grid",
                        gridTemplateColumns: "minmax(var(--space-16), 40%) 1fr auto",
                        gap: "var(--space-2)",
                        alignItems: "center",
                        fontSize: "var(--type-caption-size)",
                      }}
                    >
                      <span style={{ color: "var(--ui-text)" }}>{row.sector}</span>
                      <div
                        style={{
                          position: "relative",
                          height: "var(--space-2)",
                          background: "var(--ui-divider)",
                          borderRadius: "999px",
                        }}
                      >
                        <div
                          style={{
                            width: fillWidth,
                            height: "100%",
                            background: "var(--pos)",
                            borderRadius: "999px",
                          }}
                        />
                        <span
                          aria-hidden="true"
                          style={{
                            position: "absolute",
                            left: tickLeft,
                            top: "calc(var(--space-1) / -2)",
                            bottom: "calc(var(--space-1) / -2)",
                            width: "calc(var(--space-1) / 2)",
                            background: "var(--ui-text)",
                          }}
                        />
                      </div>
                      <div style={{ display: "flex", alignItems: "baseline", gap: "var(--space-2)", justifyContent: "flex-end" }}>
                        <strong style={{ fontWeight: "var(--type-h2-weight)", color: "var(--ui-text)" }}>
                          {formatPercent(row.weight, { digits: 0 })}
                        </strong>
                        <span
                          data-tone={tone}
                          style={{
                            color:
                              tone === "pos"
                                ? "var(--pos-text)"
                                : tone === "neg"
                                  ? "var(--neg-text)"
                                  : "var(--ui-text-muted)",
                          }}
                        >
                          {fill(copy.vsDifference, { pts })}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>

              <figcaption style={{ fontSize: "var(--type-caption-size)", color: "var(--ui-text-muted)" }}>
                {copy.vsCaption}
              </figcaption>
            </figure>
          ) : (
            <div className="border border-[var(--ui-border)]" style={cardStyle}>
              <h3 style={headingStyle}>{copy.vsTitle}</h3>
              <p
                data-testid="ex-sector-vs-unavailable"
                style={{
                  margin: 0,
                  fontSize: "var(--type-caption-size)",
                  color: "var(--ui-text-muted)",
                }}
              >
                {copy.vsReasons[payload.vs_category.reason]}
              </p>
            </div>
          )}

          <SectorRotation rotation={payload.rotation} months={months} onMonths={setMonths} />
        </div>
      </div>
    );
  };

  return (
    <section data-testid="ex-sector-card" style={{ marginTop: "var(--space-4)" }}>
      {renderBody()}
    </section>
  );
}
