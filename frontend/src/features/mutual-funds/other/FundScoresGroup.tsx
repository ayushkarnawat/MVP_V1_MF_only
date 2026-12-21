import type { CSSProperties } from "react";
import { ScoreDisclaimer } from "@/components/ScoreDisclaimer";
import { ScoreChip } from "@/features/explore/components/ScoreChip";
import { exploreScoreCardCopy } from "@/features/explore/exploreCopy";
import {
  changeText,
  countLine,
  flagChips,
  fundScoresColumns,
  fundScoresCopy,
  notRankedTooltip,
  notScoredLine,
  rankText,
} from "@/features/fund-scores/fundScoresLogic";
import type { FundScoreRow } from "@/features/fund-scores/types";
import { compareDecimalStrings } from "@/lib/decimal";
import type { FundScoresGroupProps } from "./FundScoresGroup.props";

function sortRows(rows: readonly FundScoreRow[]): FundScoreRow[] {
  return [...rows].sort((a, b) => {
    if (a.score === null && b.score !== null) return 1;
    if (a.score !== null && b.score === null) return -1;
    if (a.score !== null && b.score !== null) {
      const scoreCmp = compareDecimalStrings(b.score, a.score);
      if (scoreCmp !== 0) return scoreCmp;
    }
    if (a.fund_name !== b.fund_name) {
      return a.fund_name < b.fund_name ? -1 : 1;
    }
    return a.scheme_id < b.scheme_id ? -1 : a.scheme_id > b.scheme_id ? 1 : 0;
  });
}

function bandStyle(band: string | null): CSSProperties {
  switch (band) {
    case "Excellent":
      return { backgroundColor: "var(--pos)", color: "var(--ui-on-green)" };
    case "Good":
      return { backgroundColor: "var(--pos-bg)", color: "var(--pos-text)" };
    case "Below Average":
      return { backgroundColor: "var(--warn-bg)", color: "var(--warn-text)" };
    case "Weak":
      return { backgroundColor: "var(--neg-bg)", color: "var(--neg-text)" };
    default:
      return { backgroundColor: "var(--ui-card)", color: "var(--ui-text-muted)" };
  }
}

function changeColor(change: string | null): string {
  if (change === null) return "var(--ui-text-muted)";
  if (change.startsWith("+")) return "var(--pos-text)";
  if (change.startsWith("-")) return "var(--neg-text)";
  return "var(--ui-text-muted)";
}

export function FundScoresGroup({ data, onOpenFund }: FundScoresGroupProps) {
  if (data.status !== "ready") {
    return null;
  }

  const rows = sortRows(data.rows);

  return (
    <section
      aria-label={fundScoresCopy.groupTitle}
      data-testid="fund-scores-group"
      className="min-w-0"
      style={{ fontFamily: "var(--font-body)", color: "var(--ui-text)" }}
    >
      <p
        data-testid="fund-scores-count"
        style={{
          fontSize: "var(--type-caption-size)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
          marginBottom: "var(--space-2)",
        }}
      >
        {countLine(data.counts)}
      </p>

      <div className="overflow-x-auto">
        <table
          data-testid="fund-scores-table"
          className="w-full border-collapse text-left"
          style={{
            fontSize: "var(--type-caption-size)",
            lineHeight: "var(--type-caption-line-height)",
          }}
        >
          <caption className="sr-only">{fundScoresCopy.groupTitle}</caption>
          <thead>
            <tr style={{ borderBottom: "1px solid var(--ui-border)", color: "var(--ui-text-muted)" }}>
              {fundScoresColumns.map((col, idx) => {
                const isNumeric = idx >= 3 && idx <= 5;
                return (
                  <th
                    key={col}
                    scope="col"
                    className={`whitespace-nowrap font-semibold ${isNumeric ? "text-right" : "text-left"}`}
                    style={{
                      padding: "var(--space-2) var(--space-3)",
                      fontSize: "var(--type-caption-size)",
                    }}
                  >
                    {col}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const scored = row.score !== null && row.band !== null;
              const chips = flagChips(row);
              return (
                <tr
                  key={row.scheme_id}
                  data-testid={`fund-scores-row-${row.scheme_id}`}
                  onClick={() => onOpenFund(row.scheme_id)}
                  className="cursor-pointer transition-colors hover:bg-[var(--ui-row-hover)] motion-reduce:transition-none"
                  style={{ borderBottom: "1px solid var(--ui-border)" }}
                >
                  <td
                    className="w-full max-w-0 min-w-0 align-middle"
                    style={{ padding: "var(--space-3)" }}
                  >
                    <button
                      type="button"
                      data-testid={`fund-scores-name-${row.scheme_id}`}
                      data-clickable=""
                      data-effect="open"
                      title={row.fund_name}
                      onClick={(e) => {
                        e.stopPropagation();
                        onOpenFund(row.scheme_id);
                      }}
                      className="block w-full min-w-0 truncate text-left font-semibold focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                      style={{ color: "var(--ui-text)" }}
                    >
                      {row.fund_name}
                    </button>
                    {row.idcw_growth_twin && (
                      <p
                        data-testid={`fund-scores-growth-${row.scheme_id}`}
                        style={{
                          marginTop: "var(--space-1)",
                          fontSize: "var(--type-caption-size)",
                          color: "var(--ui-text-muted)",
                        }}
                      >
                        {exploreScoreCardCopy.growthTwin}
                      </p>
                    )}
                  </td>

                  <td
                    data-testid={`fund-scores-member-${row.scheme_id}`}
                    className="whitespace-nowrap align-middle"
                    style={{ padding: "var(--space-3)", color: "var(--ui-text)" }}
                  >
                    {row.member}
                  </td>

                  <td
                    data-testid={`fund-scores-band-${row.scheme_id}`}
                    className="align-middle"
                    style={{ padding: "var(--space-3)" }}
                  >
                    {scored ? (
                      <div
                        className="flex items-center whitespace-nowrap"
                        style={{ gap: "var(--space-2)" }}
                      >
                        <ScoreChip score={row.score} visible={true} />
                        <span
                          data-testid="score-band-pill"
                          className="inline-flex items-center rounded-full font-semibold"
                          style={{
                            ...bandStyle(row.band),
                            padding: "var(--space-1) var(--space-2)",
                            fontSize: "var(--type-caption-size)",
                          }}
                        >
                          {row.band}
                        </span>
                      </div>
                    ) : (
                      <span style={{ color: "var(--ui-text-muted)" }}>
                        {notScoredLine(row.text_key)}
                      </span>
                    )}
                  </td>

                  <td
                    data-testid={`fund-scores-score-${row.scheme_id}`}
                    className="whitespace-nowrap text-right align-middle tabular-nums"
                    style={{
                      padding: "var(--space-3)",
                      fontFamily: "var(--font-display)",
                      color: scored ? "var(--ui-text)" : "var(--ui-text-muted)",
                    }}
                  >
                    {row.score ?? "—"}
                  </td>

                  <td
                    data-testid={`fund-scores-rank-${row.scheme_id}`}
                    title={notRankedTooltip(row)}
                    className="whitespace-nowrap text-right align-middle tabular-nums"
                    style={{
                      padding: "var(--space-3)",
                      color: scored ? "var(--ui-text)" : "var(--ui-text-muted)",
                    }}
                  >
                    {rankText(row)}
                  </td>

                  <td
                    data-testid={`fund-scores-change-${row.scheme_id}`}
                    className="whitespace-nowrap text-right align-middle tabular-nums"
                    style={{
                      padding: "var(--space-3)",
                      fontFamily: "var(--font-display)",
                      color: changeColor(row.change),
                    }}
                  >
                    {changeText(row)}
                  </td>

                  <td
                    data-testid={`fund-scores-flags-${row.scheme_id}`}
                    className="whitespace-nowrap align-middle"
                    style={{ padding: "var(--space-3)" }}
                  >
                    {chips.length > 0 && (
                      <div className="flex flex-wrap" style={{ gap: "var(--space-1)" }}>
                        {chips.map((chip) => (
                          <span
                            key={chip}
                            className="inline-flex items-center font-semibold"
                            style={{
                              backgroundColor: "var(--warn-bg)",
                              color: "var(--warn-text)",
                              borderRadius: "var(--radius-sm)",
                              padding: "var(--space-1) var(--space-2)",
                              fontSize: "var(--type-caption-size)",
                            }}
                          >
                            {chip}
                          </span>
                        ))}
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div style={{ marginTop: "var(--space-2)" }}>
        <ScoreDisclaimer />
      </div>
    </section>
  );
}
