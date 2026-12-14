import { formatDate, formatPercent } from "@/lib/format";
import { exploreManagerCopy as copy } from "../exploreCopy";
import type { TrackRecord as TrackRecordData } from "../types";
import type { TrackRecordProps } from "./TrackRecord.props";

type TrackReasonKey = keyof typeof copy.trackReasons;

function isKnownTrackReason(reason: string | null): reason is TrackReasonKey {
  return reason !== null && Object.prototype.hasOwnProperty.call(copy.trackReasons, reason);
}

export function TrackRecord({ records }: TrackRecordProps) {
  if (records.length === 0) return null;

  const maxYears = records.reduce((max, record) => {
    if (record.tenure_years === null) return max;
    const years = Number(record.tenure_years);
    return Number.isFinite(years) && years > max ? years : max;
  }, 0);

  return (
    <figure
      data-testid="ex-mgr-track"
      style={{
        margin: 0,
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        display: "grid",
        gap: "var(--space-3)",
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
          {copy.trackTitle}
        </h2>
        <span
          style={{
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.trackSub}
        </span>
      </div>

      <div
        role="img"
        aria-label={copy.trackChartName}
        style={{ display: "grid", gap: "var(--space-2)" }}
      >
        {records.map((record: TrackRecordData) => {
          const yearsNum = record.tenure_years !== null ? Number(record.tenure_years) : null;
          const showBar =
            yearsNum !== null &&
            Number.isFinite(yearsNum) &&
            yearsNum > 0 &&
            maxYears > 0;
          const barWidthPct = showBar ? Math.min(100, (yearsNum / maxYears) * 100) : 0;

          const excessNum = record.excess_pts !== null ? Number(record.excess_pts) : null;
          const validExcess = excessNum !== null && Number.isFinite(excessNum);
          const tone: "pos" | "neg" | undefined =
            validExcess && excessNum > 0
              ? "pos"
              : validExcess && excessNum < 0
                ? "neg"
                : undefined;

          const barColor =
            tone === "pos"
              ? "var(--pos)"
              : tone === "neg"
                ? "var(--neg)"
                : "var(--c3)";

          const formattedValue =
            record.excess_pts !== null
              ? formatPercent(record.excess_pts, { digits: 1, signed: true })
              : "—";

          const reasonText = isKnownTrackReason(record.reason)
            ? copy.trackReasons[record.reason]
            : null;
          const clippedText =
            record.window_clipped && record.window_start !== null
              ? copy.clipped.replace("{date}", formatDate(record.window_start))
              : null;

          return (
            <div
              key={record.scheme_id}
              data-testid="ex-mgr-track-row"
              data-scheme-id={record.scheme_id}
              data-years={record.tenure_years ?? undefined}
              data-this-fund={record.is_this_fund ? "true" : undefined}
              style={{
                display: "grid",
                gridTemplateColumns: "minmax(0, 1fr) minmax(0, 2fr) auto",
                gap: "var(--space-2)",
                alignItems: "center",
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
              }}
            >
              <span
                style={{
                  display: "inline-flex",
                  flexWrap: "wrap",
                  alignItems: "center",
                  gap: "var(--space-1)",
                  color: "var(--ui-text)",
                }}
              >
                <span>{record.category_label}</span>
                {record.is_this_fund && (
                  <span
                    style={{
                      background: "var(--ui-card)",
                      color: "var(--ui-text-muted)",
                      borderRadius: "999px",
                      padding: "0 var(--space-2)",
                      fontSize: "var(--type-caption-size)",
                      lineHeight: "var(--type-caption-line-height)",
                    }}
                  >
                    {copy.thisFund}
                  </span>
                )}
              </span>

              <div
                style={{
                  position: "relative",
                  height: "var(--space-2)",
                  borderRadius: "999px",
                  background: "var(--ui-divider)",
                  overflow: "hidden",
                }}
              >
                {showBar && (
                  <span
                    style={{
                      display: "block",
                      width: `${barWidthPct}%`,
                      height: "100%",
                      borderRadius: "999px",
                      background: barColor,
                    }}
                  />
                )}
              </div>

              <b
                data-testid="ex-mgr-track-value"
                data-tone={tone}
                style={{
                  textAlign: "right",
                  fontWeight: "var(--type-body-medium-weight)",
                  fontVariantNumeric: "tabular-nums",
                  color:
                    tone === "pos"
                      ? "var(--pos-text)"
                      : tone === "neg"
                        ? "var(--neg-text)"
                        : "var(--ui-text)",
                }}
              >
                {formattedValue}
              </b>

              {reasonText !== null && (
                <span
                  data-testid="ex-mgr-track-reason"
                  style={{
                    gridColumn: "1 / -1",
                    fontSize: "var(--type-caption-size)",
                    lineHeight: "var(--type-caption-line-height)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  {reasonText}
                </span>
              )}

              {clippedText !== null && (
                <span
                  data-testid="ex-mgr-track-clipped"
                  style={{
                    gridColumn: "1 / -1",
                    fontSize: "var(--type-caption-size)",
                    lineHeight: "var(--type-caption-line-height)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  {clippedText}
                </span>
              )}
            </div>
          );
        })}
      </div>

      <figcaption
        style={{
          fontSize: "var(--type-caption-size)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        {copy.trackCaption}
      </figcaption>
    </figure>
  );
}
