import { useEffect, useId, useState, type CSSProperties } from "react";
import { Link } from "react-router";
import { ScoreDisclaimer } from "@/components/ScoreDisclaimer";
import { PERMANENT_REASONS, type ContractAScoreCard, type NotScoredReason as QaNotScoredReason } from "@/types/qaFixes";
import { getFundScore } from "../api";
import { exploreCopy, exploreScoreCardCopy as copy } from "../exploreCopy";
import { formatDate, formatPoints } from "../exploreFormat";
import type { FundScore, PreviousScore, ScoreBarKey, ScoreState, ScoreUnavailable } from "../types";
import type { ScoreCardProps } from "./ScoreCard.props";

type ScorePayload = FundScore | ContractAScoreCard | ScoreUnavailable;

interface NormalizedBar {
  key: string;
  label: string;
  weight: string;
  score: string | null;
  neutral: boolean;
}

interface NormalizedScore {
  state: ScoreState;
  notScoredReason: string | null;
  score: string | null;
  band: string | null;
  rank: number | null;
  rankVisible: boolean;
  peerCount: number | null;
  category: string | null;
  plan: "direct" | "regular" | null;
  scoreAsOf: string | null;
  methodologyVersion: string | null;
  bars: NormalizedBar[];
  incompleteMetrics: string[];
  idcwGrowthTwin: boolean;
  previous: PreviousScore | null;
  change: string | null;
  showDisclaimer: boolean;
}

function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
}

export function isPermanentNotScoredReason(reason: string | null | undefined): reason is QaNotScoredReason {
  return Boolean(reason && (PERMANENT_REASONS as readonly string[]).includes(reason));
}

export function getNotScoredChipText(reason: string | null | undefined): string | null {
  if (!isPermanentNotScoredReason(reason)) return null;
  return copy.notScoredPermanent[reason as keyof typeof copy.notScoredPermanent] ?? null;
}

export function extractNotScoredReason(raw: ScorePayload | null | undefined): string | null {
  if (!raw || ("status" in raw && raw.status === "unavailable")) return null;
  if ("parts" in raw) return raw.not_scored_reason;
  return raw.not_scored_reason ?? raw.reason ?? null;
}

function isContractScoreCard(raw: FundScore | ContractAScoreCard): raw is ContractAScoreCard {
  return "parts" in raw && Array.isArray(raw.parts);
}

function normalizeScore(raw: ScorePayload | null): NormalizedScore | null {
  if (!raw || ("status" in raw && raw.status === "unavailable")) return null;

  if (isContractScoreCard(raw)) {
    const isNotScored = raw.not_scored_reason !== null || raw.score === null;
    return {
      state: isNotScored ? "not_scored" : "ready",
      notScoredReason: raw.not_scored_reason,
      score: raw.score !== null ? raw.score.toFixed(1) : null,
      band: raw.band,
      rank: raw.rank,
      rankVisible: raw.rank !== null && raw.group_size !== null,
      peerCount: raw.group_size,
      category: raw.category,
      plan: raw.plan,
      scoreAsOf: raw.as_of,
      methodologyVersion: raw.as_of ? "2.0" : null,
      bars: raw.parts.map((part) => ({
        key: part.key,
        label: part.label,
        weight: String(part.weight_pct),
        score: part.value !== null ? String(part.value) : null,
        neutral: !part.available,
      })),
      incompleteMetrics: [],
      idcwGrowthTwin: false,
      previous: null,
      change: null,
      showDisclaimer: raw.show_disclaimer,
    };
  }

  return {
    state: raw.state,
    notScoredReason: raw.not_scored_reason ?? raw.reason,
    score: raw.score,
    band: raw.band,
    rank: raw.rank,
    rankVisible: raw.rank_visible,
    peerCount: raw.peer_count,
    category: raw.category,
    plan: raw.plan,
    scoreAsOf: raw.score_as_of,
    methodologyVersion: raw.methodology_version,
    bars: raw.bars.map((bar) => ({
      key: bar.key,
      label: copy.barLabels[bar.key] ?? bar.key,
      weight: bar.weight,
      score: bar.score,
      neutral: bar.neutral,
    })),
    incompleteMetrics: raw.incomplete_metrics,
    idcwGrowthTwin: raw.idcw_growth_twin,
    previous: raw.previous,
    change: raw.change,
    showDisclaimer: true,
  };
}

function getBandStyle(band: string | null): CSSProperties {
  switch (band) {
    case "Excellent":
    case "Good":
      return { background: "var(--pos-bg)", color: "var(--pos-text)" };
    case "Weak":
      return { background: "var(--neg-bg)", color: "var(--neg-text)" };
    default:
      return { background: "var(--ui-card)", color: "var(--ui-text-muted)" };
  }
}

function getChangeDisplay(change: string, date: string): { tone: "up" | "down" | "same"; text: string } {
  const formatted = formatPoints(change, { digits: 1 });
  const formattedDate = formatDate(date);
  if (!formatted.startsWith("+") && !formatted.startsWith("-")) {
    return { tone: "same", text: fill(copy.changeSame, { date: formattedDate }) };
  }
  if (formatted.startsWith("-")) {
    return { tone: "down", text: fill(copy.changeDown, { change: formatted.replace(/^-/, "−"), date: formattedDate }) };
  }
  return { tone: "up", text: fill(copy.changeUp, { change: formatted, date: formattedDate }) };
}

function getTemporaryNotScoredText(reason: string | null): string {
  if (reason && Object.hasOwn(copy.notScoredTemporary, reason)) {
    return copy.notScoredTemporary[reason as keyof typeof copy.notScoredTemporary];
  }
  if (reason && Object.hasOwn(copy.notScored, reason)) {
    return copy.notScored[reason as keyof typeof copy.notScored];
  }
  return copy.notScored.no_published_score;
}

function getNoteText(data: NormalizedScore): string | null {
  switch (data.state) {
    case "provisional":
      return copy.notes.provisional;
    case "data_incomplete": {
      const labels = data.incompleteMetrics
        .map((key) => copy.barLabels[key as ScoreBarKey])
        .filter(Boolean);
      return labels.length > 0 ? fill(copy.notes.data_incomplete, { metrics: labels.join(", ") }) : null;
    }
    case "small_peer_group":
      return data.peerCount !== null ? fill(copy.notes.small_peer_group, { n: data.peerCount }) : null;
    case "held":
      return copy.notes.held;
    case "not_scored":
      return getTemporaryNotScoredText(data.notScoredReason);
    case "ready":
      return null;
  }
}

export function ScoreCard({ schemeId, prefetched }: ScoreCardProps) {
  const headingId = useId();
  const [loaded, setLoaded] = useState<{ id: string; data: ScorePayload | null } | null>(null);

  useEffect(() => {
    if (prefetched !== undefined) return;
    const controller = new AbortController();
    getFundScore(schemeId, controller.signal)
      .then((res) => {
        if (controller.signal.aborted) return;
        setLoaded({ id: schemeId, data: res });
      })
      .catch(() => {
        if (controller.signal.aborted) return;
        setLoaded({ id: schemeId, data: null });
      });
    return () => controller.abort();
  }, [schemeId, prefetched]);

  const raw = prefetched !== undefined ? prefetched : (loaded?.id === schemeId ? loaded.data : null);
  const data = normalizeScore(raw);
  if (!data) return null;

  // Mockup 13: permanent not-scored funds show one chip in the header and no card at all.
  if (isPermanentNotScoredReason(data.notScoredReason)) {
    return null;
  }

  // Mockup 13: temporary not-scored funds show a slim one-line card with no seven-dash rows.
  if (data.state === "not_scored") {
    return (
      <section
        data-testid="ex-score-card"
        aria-labelledby={headingId}
        style={{
          marginTop: "var(--space-4)",
          background: "var(--ui-elevated)",
          border: "1px solid var(--ui-border)",
          borderRadius: "var(--radius-md)",
          padding: "var(--space-3) var(--space-4)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-3)",
          fontFamily: "var(--font-body)",
          color: "var(--ui-text)",
        }}
      >
        <div
          data-testid="ex-score-state"
          data-state="not_scored"
          style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: "var(--space-2)" }}
        >
          <h3
            id={headingId}
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              fontWeight: "var(--type-body-medium-weight)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.cardTitle}
          </h3>
          <span
            data-testid="ex-score-note"
            className="rounded-full"
            style={{
              padding: "2px 10px",
              background: "var(--ui-card)",
              color: "var(--ui-text-muted)",
              fontSize: "var(--type-caption-size)",
              fontWeight: "var(--type-body-medium-weight)",
            }}
          >
            {getTemporaryNotScoredText(data.notScoredReason)}
          </span>
        </div>
      </section>
    );
  }

  const showRank =
    data.rankVisible &&
    data.rank !== null &&
    data.peerCount !== null &&
    data.category !== null &&
    data.plan !== null &&
    data.scoreAsOf !== null;

  const noteText = getNoteText(data);
  const changeDisplay =
    data.change !== null && data.previous !== null
      ? getChangeDisplay(data.change, data.previous.as_of)
      : null;

  const toneColor =
    changeDisplay?.tone === "up"
      ? "var(--pos-text)"
      : changeDisplay?.tone === "down"
        ? "var(--neg-text)"
        : "var(--ui-text-muted)";

  return (
    <section
      data-testid="ex-score-card"
      aria-labelledby={headingId}
      style={{
        marginTop: "var(--space-4)",
        background: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-md)",
        padding: "var(--space-6)",
        display: "grid",
        gap: "var(--space-2)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      <div
        data-testid="ex-score-state"
        data-state={data.state}
        style={{ display: "grid", gap: "var(--space-1)" }}
      >
        {/* Header: "Unifolio score", 34px score + band chip on left; date and method on right */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: "var(--space-3)",
          }}
        >
          <div>
            <h3
              id={headingId}
              style={{
                margin: 0,
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-body-weight)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {copy.cardTitle}
            </h3>
            {data.score !== null && (
              <div
                data-testid="ex-score-headline"
                style={{
                  display: "flex",
                  alignItems: "baseline",
                  flexWrap: "wrap",
                  gap: "var(--space-2)",
                  marginTop: "2px",
                }}
              >
                <span
                  data-testid="ex-score-value"
                  style={{
                    fontFamily: "var(--font-display)",
                    fontSize: "34px",
                    fontWeight: 600,
                    letterSpacing: "-0.02em",
                    lineHeight: 1.1,
                    color: "var(--ui-text)",
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {data.score}
                </span>
                {data.band !== null && (
                  <span
                    data-testid="ex-score-band"
                    className="rounded-full"
                    style={{
                      padding: "2px 10px",
                      fontSize: "11px",
                      fontWeight: 500,
                      lineHeight: "var(--type-caption-line-height)",
                      ...getBandStyle(data.band),
                    }}
                  >
                    {data.band}
                  </span>
                )}
                {changeDisplay && (
                  <span
                    data-testid="ex-score-change"
                    data-tone={changeDisplay.tone}
                    style={{
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-h1-weight)",
                      lineHeight: "var(--type-caption-line-height)",
                      color: toneColor,
                    }}
                  >
                    {changeDisplay.text}
                  </span>
                )}
              </div>
            )}
          </div>

          {(data.scoreAsOf !== null || data.methodologyVersion !== null) && (
            <div
              data-testid="ex-score-asof"
              style={{
                fontSize: "var(--type-caption-size)",
                lineHeight: 1.5,
                color: "var(--ui-text-muted)",
                textAlign: "right",
              }}
            >
              {data.scoreAsOf !== null && (
                <div>{fill(copy.asOf, { date: formatDate(data.scoreAsOf) })}</div>
              )}
              {data.methodologyVersion !== null && (
                <div>{fill(copy.methodVersion, { version: data.methodologyVersion })}</div>
              )}
            </div>
          )}
        </div>

        {showRank && (
          <p
            data-testid="ex-score-rank"
            style={{
              margin: "6px 0 12px",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text)",
            }}
          >
            {fill(copy.rank, {
              rank: data.rank!,
              peers: data.peerCount!,
              category: data.category!,
              plan: data.plan === "direct" ? exploreCopy.category.planDirect : exploreCopy.category.planRegular,
            })}
          </p>
        )}

        {noteText !== null && (
          <p
            data-testid="ex-score-note"
            style={{
              margin: "0 0 var(--space-2)",
              background: "var(--ui-card)",
              borderRadius: "var(--radius-sm)",
              padding: "var(--space-2) var(--space-3)",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {noteText}
          </p>
        )}

        {data.idcwGrowthTwin && (
          <p
            data-testid="ex-score-twin"
            style={{
              margin: "0 0 var(--space-2)",
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.growthTwin}
          </p>
        )}

        <div>
          {data.bars.map((bar) => {
            const isNeutral = bar.neutral || bar.score === null;
            const barWidth = isNeutral ? "50%" : `${bar.score}%`;
            const numericValue = isNeutral ? 50 : Number(bar.score);
            return (
              <div
                key={bar.key}
                data-testid="ex-score-bar"
                data-key={bar.key}
                data-neutral={String(bar.neutral)}
                style={{
                  padding: "11px 0",
                  borderTop: "1px solid var(--ui-divider)",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: "7px",
                    gap: "var(--space-2)",
                  }}
                >
                  <span
                    style={{
                      fontSize: "var(--type-caption-size)",
                      lineHeight: "var(--type-caption-line-height)",
                      color: "var(--ui-text)",
                    }}
                  >
                    {bar.label}
                    <span
                      data-testid="ex-score-bar-weight"
                      style={{
                        fontSize: "11px",
                        color: "var(--ui-text-muted)",
                        marginLeft: "4px",
                      }}
                    >
                      {fill(copy.weight, { weight: bar.weight })}
                    </span>
                  </span>

                  {isNeutral ? (
                    <span
                      data-testid="ex-score-bar-value"
                      className="rounded-full"
                      style={{
                        padding: "2px 10px",
                        background: "var(--ui-card)",
                        color: "var(--ui-text-muted)",
                        fontSize: "11px",
                        fontWeight: 500,
                      }}
                    >
                      {copy.barNotAvailable}
                    </span>
                  ) : (
                    <span
                      data-testid="ex-score-bar-value"
                      style={{
                        fontSize: "var(--type-caption-size)",
                        fontVariantNumeric: "tabular-nums",
                        color: "var(--ui-text)",
                      }}
                    >
                      {bar.score}
                    </span>
                  )}
                </div>

                <div
                  role="meter"
                  aria-label={bar.label}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={numericValue}
                  className="rounded-full"
                  style={{
                    height: "var(--space-1)",
                    background: "var(--ui-divider)",
                    overflow: "hidden",
                  }}
                >
                  <div
                    className="rounded-full"
                    style={{
                      width: barWidth,
                      height: "100%",
                      background: isNeutral ? "var(--ui-disabled-text)" : "var(--pos)",
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>

        <div
          style={{
            borderTop: "1px solid var(--ui-divider)",
            paddingTop: "14px",
            marginTop: "2px",
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          <div data-testid="qf-sc-band-scale">{copy.bandScale}</div>
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "var(--space-3)",
              marginTop: "6px",
            }}
          >
            {data.showDisclaimer ? <ScoreDisclaimer /> : <span />}
            <Link
              to="/explore/methodology"
              data-testid="ex-score-method-link"
              className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
              style={{
                color: "var(--ui-text-muted)",
                textDecoration: "underline",
              }}
            >
              {copy.methodLink}
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
