import { useEffect, useId, useState } from "react";
import { Link } from "react-router";
import { getFundScore } from "../api";
import { exploreCopy, exploreScoreCardCopy as copy } from "../exploreCopy";
import { formatDate, formatPoints } from "../exploreFormat";
import type { FundScore, ScoreBarKey } from "../types";
import type { ScoreCardProps } from "./ScoreCard.props";

const DASH = "—";

function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
}

function getChangeDisplay(change: string, date: string): { tone: "up" | "down" | "same"; text: string } {
  // sign and arrow agree, and a change that rounds to 0.0 shows no arrow (owner decision 8 Dec evening, item 6; closes F9)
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

function getNoteText(data: FundScore): string | null {
  switch (data.state) {
    case "provisional":
      return copy.notes.provisional;
    case "data_incomplete": {
      const labels = data.incomplete_metrics
        .map((key) => copy.barLabels[key as ScoreBarKey])
        .filter(Boolean);
      return labels.length > 0 ? fill(copy.notes.data_incomplete, { metrics: labels.join(", ") }) : null;
    }
    case "small_peer_group":
      return data.peer_count !== null ? fill(copy.notes.small_peer_group, { n: data.peer_count }) : null;
    case "held":
      return copy.notes.held;
    case "not_scored":
      return (data.reason && copy.notScored[data.reason]) || copy.notScored.no_published_score;
    case "ready":
      return null;
  }
}

export function ScoreCard({ schemeId }: ScoreCardProps) {
  const headingId = useId();
  // Keep the id with the data so a schemeId change never renders the previous fund's score.
  const [loaded, setLoaded] = useState<{ id: typeof schemeId; data: FundScore | null } | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    getFundScore(schemeId, controller.signal)
      .then((res) => {
        if (controller.signal.aborted) return;
        setLoaded({ id: schemeId, data: res.status === "ready" ? res : null });
      })
      .catch(() => {
        if (controller.signal.aborted) return;
        setLoaded({ id: schemeId, data: null });
      });
    return () => controller.abort();
  }, [schemeId]);

  const data = loaded?.id === schemeId ? loaded.data : null;
  if (!data) return null;

  const showRank =
    data.rank_visible &&
    data.rank !== null &&
    data.peer_count !== null &&
    data.category !== null &&
    data.plan !== null &&
    data.score_as_of !== null;

  const showPeers = showRank && data.peer_scores.length > 0;
  const selfIndex = data.score !== null ? data.peer_scores.lastIndexOf(data.score) : -1;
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
        borderRadius: "var(--radius-lg)",
        padding: "var(--space-4)",
        display: "grid",
        gap: "var(--space-3)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          flexWrap: "wrap",
          gap: "var(--space-2)",
        }}
      >
        <h3
          id={headingId}
          style={{
            margin: 0,
            fontFamily: "var(--type-h2-font)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
            color: "var(--ui-text)",
          }}
        >
          {copy.cardTitle}
        </h3>
        {data.category !== null && (
          <span
            style={{
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {fill(copy.cardSub, { category: data.category })}
          </span>
        )}
      </div>

      <div
        data-testid="ex-score-state"
        data-state={data.state}
        style={{ display: "grid", gap: "var(--space-3)" }}
      >
        {data.score !== null && (
          <div
            data-testid="ex-score-headline"
            style={{
              display: "flex",
              alignItems: "baseline",
              flexWrap: "wrap",
              gap: "var(--space-3)",
            }}
          >
            <span
              data-testid="ex-score-value"
              style={{
                fontFamily: "var(--type-display-font)",
                fontSize: "var(--type-display-size)",
                fontWeight: "var(--type-display-weight)",
                lineHeight: "var(--type-display-line-height)",
                color: "var(--ui-text)",
              }}
            >
              {data.score}
            </span>
            {data.band !== null && (
              <span
                data-testid="ex-score-band"
                className="rounded-full"
                style={{
                  padding: "var(--space-1) var(--space-2)",
                  background: "var(--ui-card)",
                  border: "1px solid var(--ui-border)",
                  fontSize: "var(--type-caption-size)",
                  fontWeight: "var(--type-h1-weight)",
                  lineHeight: "var(--type-caption-line-height)",
                  color: "var(--ui-text)",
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

        {showRank && (
          <p
            data-testid="ex-score-rank"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {fill(copy.rank, {
              rank: data.rank!,
              peers: data.peer_count!,
              category: data.category!,
              plan: data.plan === "direct" ? exploreCopy.category.planDirect : exploreCopy.category.planRegular,
              date: formatDate(data.score_as_of),
            })}
          </p>
        )}

        {noteText !== null && (
          <p
            data-testid="ex-score-note"
            style={{
              margin: 0,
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

        {data.idcw_growth_twin && (
          <p
            data-testid="ex-score-twin"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.growthTwin}
          </p>
        )}

        <div style={{ display: "grid" }}>
          {data.bars.map((bar, index) => {
            const label = copy.barLabels[bar.key];
            const hasMeter = !bar.neutral && bar.score !== null;
            return (
              <div
                key={bar.key}
                data-testid="ex-score-bar"
                data-key={bar.key}
                data-neutral={String(bar.neutral)}
                style={{
                  display: "grid",
                  gridTemplateColumns: "minmax(0, 1.4fr) auto minmax(0, 1fr) auto",
                  alignItems: "center",
                  gap: "var(--space-3)",
                  padding: "var(--space-2) 0",
                  borderBottom:
                    index < data.bars.length - 1 ? "1px solid var(--ui-divider)" : "none",
                }}
              >
                <div style={{ minWidth: 0 }}>
                  <span
                    style={{
                      fontSize: "var(--type-caption-size)",
                      lineHeight: "var(--type-caption-line-height)",
                      color: "var(--ui-text)",
                    }}
                  >
                    {label}
                  </span>
                  {bar.neutral && (
                    <p
                      style={{
                        margin: 0,
                        fontSize: "var(--type-caption-size)",
                        lineHeight: "var(--type-caption-line-height)",
                        color: "var(--ui-text-muted)",
                      }}
                    >
                      {copy.barNeutral}
                    </p>
                  )}
                </div>

                <span
                  data-testid="ex-score-bar-weight"
                  style={{
                    fontSize: "var(--type-caption-size)",
                    lineHeight: "var(--type-caption-line-height)",
                    color: "var(--ui-text-muted)",
                    whiteSpace: "nowrap",
                  }}
                >
                  {fill(copy.weight, { weight: bar.weight })}
                </span>

                {hasMeter ? (
                  <div
                    role="meter"
                    aria-label={label}
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={Number(bar.score)}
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
                        width: `${bar.score}%`,
                        height: "100%",
                        background: "var(--pos)",
                      }}
                    />
                  </div>
                ) : (
                  <span aria-hidden="true" />
                )}

                <span
                  data-testid="ex-score-bar-value"
                  style={{
                    fontSize: "var(--type-caption-size)",
                    fontWeight: "var(--type-h1-weight)",
                    lineHeight: "var(--type-caption-line-height)",
                    color: "var(--ui-text)",
                    textAlign: "right",
                    whiteSpace: "nowrap",
                  }}
                >
                  {hasMeter ? bar.score : DASH}
                </span>
              </div>
            );
          })}
        </div>

        {showPeers && (
          <figure
            data-testid="ex-score-peers"
            style={{ margin: 0, display: "grid", gap: "var(--space-2)" }}
          >
            <div
              role="img"
              aria-label={fill(copy.peersChartName, {
                peers: data.peer_scores.length,
                category: data.category!,
              })}
              style={{
                position: "relative",
                height: "var(--space-3)",
                display: "flex",
                alignItems: "center",
              }}
            >
              <div
                className="rounded-full"
                style={{
                  position: "absolute",
                  left: 0,
                  right: 0,
                  height: "var(--space-1)",
                  background: "var(--ui-divider)",
                }}
              />
              {data.peer_scores.map((peerScore, index) => {
                const isSelf = index === selfIndex;
                return (
                  <span
                    key={index}
                    data-testid="ex-score-peer"
                    data-self={String(isSelf)}
                    className="rounded-full"
                    style={{
                      position: "absolute",
                      left: `${peerScore}%`,
                      transform: "translateX(-50%)",
                      width: isSelf ? "var(--space-3)" : "var(--space-2)",
                      height: isSelf ? "var(--space-3)" : "var(--space-2)",
                      background: isSelf ? "var(--pos)" : "var(--ui-text-muted)",
                      opacity: isSelf ? 1 : 0.4,
                    }}
                  />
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
              {copy.peersCaption}
            </figcaption>
          </figure>
        )}

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "baseline",
            gap: "var(--space-3)",
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
          }}
        >
          {data.score_as_of !== null && data.methodology_version !== null && (
            <p
              data-testid="ex-score-asof"
              style={{ margin: 0, color: "var(--ui-text-muted)" }}
            >
              {fill(copy.asOf, {
                date: formatDate(data.score_as_of),
                version: data.methodology_version,
              })}
            </p>
          )}
          <Link
            to="/explore/methodology"
            data-testid="ex-score-method-link"
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
            style={{
              color: "var(--pos-text)",
              fontWeight: "var(--type-h1-weight)",
              textDecoration: "none",
            }}
          >
            {copy.methodLink}
          </Link>
        </div>
      </div>
    </section>
  );
}
