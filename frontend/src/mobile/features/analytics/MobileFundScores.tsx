import { useId } from "react";
import { ScoreDisclaimer } from "@/components/ScoreDisclaimer";
import { compareDecimalStrings } from "@/lib/decimal";
import { exploreScoreCardCopy } from "@/features/explore/exploreCopy";
import {
  countLine,
  fundScoresCopy,
  mobileRankText,
  notScoredLine,
} from "@/features/fund-scores/fundScoresLogic";
import type { FundScoreRow } from "@/features/fund-scores/types";
import type { MobileFundScoresProps } from "./MobileFundScores.props";

const BAND_STYLES: Record<string, { background: string; color: string }> = {
  Excellent: { background: "var(--pos)", color: "var(--ui-on-green)" },
  Good: { background: "var(--pos-bg)", color: "var(--pos-text)" },
  Average: { background: "var(--ui-card)", color: "var(--ui-text-muted)" },
  "Below Average": { background: "var(--warn-bg)", color: "var(--warn-text)" },
  Weak: { background: "var(--neg-bg)", color: "var(--neg-text)" },
};

function compareRows(a: FundScoreRow, b: FundScoreRow): number {
  const aScored = a.score !== null;
  const bScored = b.score !== null;
  if (aScored !== bScored) return aScored ? -1 : 1;
  if (a.score !== null && b.score !== null) {
    const scoreCmp = compareDecimalStrings(b.score, a.score);
    if (scoreCmp !== 0) return scoreCmp;
  }
  if (a.fund_name !== b.fund_name) return a.fund_name < b.fund_name ? -1 : 1;
  if (a.scheme_id !== b.scheme_id) return a.scheme_id < b.scheme_id ? -1 : 1;
  return 0;
}

export function MobileFundScores({ data, onOpenFund }: MobileFundScoresProps) {
  const headingId = useId();

  if (data.status !== "ready") return null;

  const sortedRows = [...data.rows].sort(compareRows);

  return (
    <section
      aria-labelledby={headingId}
      data-testid="mobile-fund-scores"
      className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
    >
      <h2
        id={headingId}
        style={{
          fontFamily: "var(--font-display)",
          fontSize: "var(--type-h2-size)",
          fontWeight: "var(--type-h2-weight)",
          lineHeight: "var(--type-h2-line-height)",
          color: "var(--ui-text)",
        }}
      >
        {fundScoresCopy.mobileHeading}
      </h2>
      <p
        data-testid="mobile-fund-scores-count"
        className="mt-[var(--space-1)]"
        style={{
          fontFamily: "var(--font-body)",
          fontSize: "var(--type-caption-size)",
          fontWeight: "var(--type-caption-weight)",
          lineHeight: "var(--type-caption-line-height)",
          color: "var(--ui-text-muted)",
        }}
      >
        {countLine(data.counts)}
      </p>

      <ul
        data-testid="mobile-fund-scores-list"
        className="mt-[var(--space-3)] divide-y divide-[var(--ui-divider)]"
      >
        {sortedRows.map((row) => {
          const isScored = row.score !== null && row.band !== null;
          const bandStyle =
            row.band && Object.hasOwn(BAND_STYLES, row.band)
              ? BAND_STYLES[row.band]
              : BAND_STYLES.Average;

          return (
            <li
              key={row.scheme_id}
              data-testid={`mobile-fund-scores-row-${row.scheme_id}`}
              onClick={() => onOpenFund(row.scheme_id)}
              className="flex items-center justify-between gap-[var(--space-3)] py-[var(--space-3)] cursor-pointer motion-reduce:transition-none"
            >
              <div className="min-w-0 flex-1">
                <button
                  type="button"
                  data-testid={`mobile-fund-scores-name-${row.scheme_id}`}
                  title={row.fund_name}
                  onClick={(e) => {
                    e.stopPropagation();
                    onOpenFund(row.scheme_id);
                  }}
                  className="block w-full truncate text-left rounded-[var(--radius-sm)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ui-focus)] motion-reduce:transition-none"
                  style={{
                    fontFamily: "var(--font-body)",
                    fontSize: "var(--type-body-size)",
                    fontWeight: 700,
                    lineHeight: "var(--type-body-line-height)",
                    color: "var(--ui-text)",
                  }}
                >
                  {row.fund_name}
                </button>

                {isScored ? (
                  <div
                    data-testid={`mobile-fund-scores-rank-${row.scheme_id}`}
                    style={{
                      fontFamily: "var(--font-body)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-caption-weight)",
                      lineHeight: "var(--type-caption-line-height)",
                      color: "var(--ui-text-muted)",
                    }}
                  >
                    {mobileRankText(row)}
                  </div>
                ) : (
                  <div
                    style={{
                      fontFamily: "var(--font-body)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-caption-weight)",
                      lineHeight: "var(--type-caption-line-height)",
                      color: "var(--ui-text-muted)",
                    }}
                  >
                    {notScoredLine(row.text_key)}
                  </div>
                )}

                {row.idcw_growth_twin && (
                  <div
                    data-testid={`mobile-fund-scores-growth-${row.scheme_id}`}
                    style={{
                      fontFamily: "var(--font-body)",
                      fontSize: "var(--type-caption-size)",
                      fontWeight: "var(--type-caption-weight)",
                      lineHeight: "var(--type-caption-line-height)",
                      color: "var(--ui-text-muted)",
                    }}
                  >
                    {exploreScoreCardCopy.growthTwin}
                  </div>
                )}
              </div>

              {isScored && (
                <div className="flex-none text-right">
                  <div data-testid={`mobile-fund-scores-band-${row.scheme_id}`}>
                    <span
                      data-testid="score-band-pill"
                      className="inline-block rounded-[999px] px-[var(--space-2)] py-[var(--space-1)]"
                      style={{
                        fontFamily: "var(--font-body)",
                        fontSize: "var(--type-caption-size)",
                        fontWeight: "var(--type-h2-weight)",
                        lineHeight: "var(--type-caption-line-height)",
                        background: bandStyle.background,
                        color: bandStyle.color,
                      }}
                    >
                      {row.band}
                    </span>
                  </div>
                  <div
                    data-testid={`mobile-fund-scores-score-${row.scheme_id}`}
                    className="mt-[var(--space-1)] tabular-nums"
                    style={{
                      fontFamily: "var(--font-display)",
                      fontSize: "var(--type-body-size)",
                      fontWeight: 700,
                      lineHeight: "var(--type-data-line-height)",
                      color: "var(--ui-text)",
                    }}
                  >
                    {row.score}
                  </div>
                </div>
              )}
            </li>
          );
        })}
      </ul>
      <div className="mt-[var(--space-3)]">
        <ScoreDisclaimer />
      </div>
    </section>
  );
}
