import { useId, useState } from "react";
import { formatPercent } from "@/lib/format";
import { diffDecimalStrings } from "@/lib/decimal";
import { exploreCopy, exploreOverviewExtrasCopy as copy } from "../exploreCopy";
import type { MissingTag, ReportCard as ReportCardData } from "../types";
import type { ReportCardProps } from "./ReportCard.props";

type Tag = ReportCardData["tags"][number];

const cardStyle = {
  background: "var(--ui-elevated)",
  border: "1px solid var(--ui-border)",
  borderRadius: "var(--radius-lg)",
  padding: "var(--space-4)",
  display: "grid",
  gap: "var(--space-3)",
  fontFamily: "var(--font-body)",
} as const;

const headingStyle = {
  margin: 0,
  fontFamily: "var(--type-h2-font)",
  fontSize: "var(--type-body-size)",
  fontWeight: "var(--type-h2-weight)",
  color: "var(--ui-text)",
} as const;

function formatTagRow(
  tag: Tag,
  categoryLabel: string,
  hidePercentile: boolean,
): { line: string | null; word: string | null } {
  if (tag.status === "unavailable") {
    const missing = tag as MissingTag;
    if (missing.key === "cost" && missing.expense_ratio_value != null) {
      return {
        line: copy.expenseRatioLine.replace("{value}", missing.expense_ratio_value),
        word: null,
      };
    }
    return {
      line: copy.missing[missing.reason],
      word: null,
    };
  }

  if (
    hidePercentile &&
    (tag.key === "returns" ||
      tag.key === "cost" ||
      tag.key === "fund_size" ||
      (tag.key === "risk" && tag.basis !== "riskometer"))
  ) {
    return { line: null, word: tag.word };
  }

  switch (tag.key) {
    case "returns": {
      const cat = categoryLabel.toLowerCase();
      const template = /\bfunds?$/i.test(cat.trim()) ? copy.returnsLineCategoryAsShown : copy.returnsLine;
      return {
        line: template
          .replace("{pct}", formatPercent(tag.pct, { digits: 0 }))
          .replace("{category}", cat),
        word: tag.word,
      };
    }
    case "consistency":
      return {
        line:
          "wins" in tag && tag.wins != null && tag.total != null
            ? copy.consistencyLine
                .replace("{wins}", String(tag.wins))
                .replace("{total}", String(tag.total))
            : "",
        word: tag.word,
      };
    case "risk":
      return {
        line:
          tag.basis === "riskometer"
            ? copy.riskometerLine.replace("{word}", tag.word)
            : copy.riskLevelLine.replace("{pct}", formatPercent(tag.pct, { digits: 0 })),
        word: tag.word,
      };
    case "cost": {
      // 100 minus the level percentile, in decimal strings (review Low, 8 Dec)
      const cheaperPct = formatPercent(diffDecimalStrings("100", tag.pct), { digits: 0 });
      return {
        line: copy.costLine.replace("{pct}", cheaperPct),
        word: tag.word,
      };
    }
    case "fund_size":
      return {
        line: copy.sizeLine.replace("{pct}", formatPercent(tag.pct, { digits: 0 })),
        word: tag.word,
      };
    case "manager":
      return {
        line: copy.managerLine.replace("{years}", tag.tenure_years),
        word: copy.managerValue.replace("{years}", tag.tenure_years),
      };
  }
}

/** Neutral comparison report card of a fund against similar funds. */
export function ReportCard({ card, categoryLabel }: ReportCardProps) {
  const [howOpen, setHowOpen] = useState(false);
  const howBodyId = useId();

  if (card.status === "unavailable") {
    if (card.reason === "pool_under_minimum") {
      return (
        <section
          data-testid="ex-ov-report"
          aria-label={exploreCopy.fund.reportCard}
          style={cardStyle}
        >
          <h2 style={headingStyle}>{exploreCopy.fund.reportCard}</h2>
          <p
            data-testid="ex-ov-report-unavailable"
            style={{
              margin: 0,
              fontSize: "var(--type-body-size)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.poolUnderMinimum}
          </p>
        </section>
      );
    }
    return null;
  }

  return (
    <section
      data-testid="ex-ov-report"
      aria-label={exploreCopy.fund.reportCard}
      style={cardStyle}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "baseline",
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <h2 style={headingStyle}>{exploreCopy.fund.reportCard}</h2>
        <span
          style={{
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.reportSub}
        </span>
      </div>

      {card.pool.flag === "small_peer_group" && (
        <p
          data-testid="ex-ov-report-small-group"
          style={{
            margin: 0,
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.smallPeerGroup.replace("{peers}", String(card.pool.size))}
        </p>
      )}

      <table
        aria-label={exploreCopy.fund.reportCard}
        style={{
          width: "100%",
          borderCollapse: "collapse",
          fontSize: "var(--type-body-size)",
        }}
      >
        <tbody>
          {card.tags.map((tag) => {
            const { line, word } = formatTagRow(tag, categoryLabel, card.pool.flag === "not_ranked" || card.rank_visible === false);
            return (
              <tr
                key={tag.key}
                data-testid="ex-ov-report-tag"
                data-key={tag.key}
                style={{ borderBottom: "1px solid var(--ui-divider)" }}
              >
                <th
                  scope="row"
                  style={{
                    width: "15%",
                    textAlign: "left",
                    fontWeight: "var(--type-body-weight)",
                    color: "var(--ui-text)",
                    padding: "var(--space-2) var(--space-3) var(--space-2) 0",
                    verticalAlign: "top",
                  }}
                >
                  {copy.tagLabels[tag.key]}
                </th>
                <td
                  data-testid="ex-ov-report-line"
                  style={{
                    color: "var(--ui-text-muted)",
                    padding: "var(--space-2) var(--space-3)",
                    verticalAlign: "top",
                  }}
                >
                  {line}
                </td>
                <td
                  style={{
                    textAlign: "right",
                    padding: "var(--space-2) 0 var(--space-2) var(--space-3)",
                    verticalAlign: "top",
                    whiteSpace: "nowrap",
                  }}
                >
                  {word !== null && (
                    <b
                      data-testid="ex-ov-report-word"
                      style={{
                        fontWeight: "var(--type-body-medium-weight)",
                        color: "var(--ui-text)",
                      }}
                    >
                      {word}
                    </b>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "baseline",
          gap: "var(--space-2)",
        }}
      >
        <p
          data-testid="ex-ov-report-disclaimer"
          style={{
            margin: 0,
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.disclaimer}
        </p>
        <button
          type="button"
          data-testid="ex-ov-report-how"
          aria-expanded={howOpen}
          aria-controls={howBodyId}
          onClick={() => setHowOpen((prev) => !prev)}
          className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
          style={{
            background: "none",
            border: "none",
            padding: 0,
            cursor: "pointer",
            fontFamily: "inherit",
            fontSize: "var(--type-caption-size)",
            fontWeight: "var(--type-body-medium-weight)",
            color: "var(--pos-text)",
          }}
        >
          {copy.howTagsSet}
        </button>
      </div>

      {howOpen && (
        <p
          id={howBodyId}
          data-testid="ex-ov-report-how-body"
          style={{
            margin: 0,
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.howTagsBody.replace("{peers}", String(card.pool.size))}
        </p>
      )}
    </section>
  );
}
