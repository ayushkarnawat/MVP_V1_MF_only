import { ScoreDisclaimer } from "@/components/ScoreDisclaimer";
import { exploreScoreCardCopy } from "@/features/explore/exploreCopy";
import {
  changeText,
  countLine,
  flagChips,
  fundScoresColumns,
  fundScoresCopy,
  notScoredLine,
  rankText,
} from "@/features/fund-scores/fundScoresLogic";
import type { FundScoreRow } from "@/features/fund-scores/types";
import type { FundScoresPageProps } from "./FundScoresPage.props";
import { SectionHeading } from "./SectionHeading";
import "./fund-scores-print.css";

function compareDecimalDesc(a: string, b: string): number {
  const [aInt = "0", aFrac = ""] = a.trim().split(".");
  const [bInt = "0", bFrac = ""] = b.trim().split(".");
  const intLen = Math.max(aInt.length, bInt.length);
  const fracLen = Math.max(aFrac.length, bFrac.length);
  const aNorm = aInt.padStart(intLen, "0") + aFrac.padEnd(fracLen, "0");
  const bNorm = bInt.padStart(intLen, "0") + bFrac.padEnd(fracLen, "0");
  if (aNorm === bNorm) return 0;
  return bNorm > aNorm ? 1 : -1;
}

function sortRows(rows: readonly FundScoreRow[]): FundScoreRow[] {
  return [...rows].sort((a, b) => {
    const aScored = a.score !== null && a.state !== "not_scored";
    const bScored = b.score !== null && b.state !== "not_scored";
    if (aScored !== bScored) return aScored ? -1 : 1;
    if (aScored && bScored && a.score !== null && b.score !== null) {
      const scoreDiff = compareDecimalDesc(a.score, b.score);
      if (scoreDiff !== 0) return scoreDiff;
    }
    const nameDiff = a.fund_name.localeCompare(b.fund_name);
    if (nameDiff !== 0) return nameDiff;
    return a.scheme_id.localeCompare(b.scheme_id);
  });
}

export function FundScoresPage({ data }: FundScoresPageProps) {
  if (!data || data.status !== "ready") return null;
  const rows = sortRows(data.rows);

  return (
    <section
      className="print-fund-scores"
      aria-label={fundScoresCopy.groupTitle}
      data-testid="print-fund-scores"
    >
      <SectionHeading title={fundScoresCopy.groupTitle} />
      <p className="print-fund-scores-count" data-testid="print-fund-scores-count">
        {countLine(data.counts)}
      </p>
      <table className="print-fund-scores-table" data-testid="print-fund-scores-table">
        <thead>
          <tr>
            {fundScoresColumns.map((col, idx) => (
              <th
                key={col}
                scope="col"
                className={idx >= 3 && idx <= 5 ? "print-fund-scores-num" : undefined}
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const isNotScored = row.state === "not_scored";
            const flags = flagChips(row);
            return (
              <tr
                key={row.scheme_id}
                className="print-fund-scores-row"
                data-testid={`print-fund-scores-row-${row.scheme_id}`}
              >
                <td
                  className="print-fund-scores-name"
                  data-testid={`print-fund-scores-name-${row.scheme_id}`}
                >
                  <span className="print-fund-scores-fund-title">{row.fund_name}</span>
                  {row.idcw_growth_twin && (
                    <span
                      className="print-fund-scores-growth"
                      data-testid={`print-fund-scores-growth-${row.scheme_id}`}
                    >
                      {exploreScoreCardCopy.growthTwin}
                    </span>
                  )}
                </td>
                <td
                  className="print-fund-scores-member"
                  data-testid={`print-fund-scores-member-${row.scheme_id}`}
                >
                  {row.member}
                </td>
                <td
                  className={isNotScored ? "print-fund-scores-band print-fund-scores-muted" : "print-fund-scores-band"}
                  data-testid={`print-fund-scores-band-${row.scheme_id}`}
                >
                  {isNotScored ? (
                    notScoredLine(row.text_key)
                  ) : row.band ? (
                    <span
                      className={`print-fund-scores-band-pill print-fund-scores-band-${row.band.toLowerCase().replace(/\s+/g, "-")}`}
                      data-testid="score-band-pill"
                    >
                      {row.band}
                    </span>
                  ) : null}
                </td>
                <td
                  className="print-fund-scores-num"
                  data-testid={`print-fund-scores-score-${row.scheme_id}`}
                >
                  {isNotScored ? "—" : (row.score ?? "—")}
                </td>
                <td
                  className="print-fund-scores-num"
                  data-testid={`print-fund-scores-rank-${row.scheme_id}`}
                >
                  {rankText(row)}
                </td>
                <td
                  className="print-fund-scores-num"
                  data-testid={`print-fund-scores-change-${row.scheme_id}`}
                >
                  {changeText(row)}
                </td>
                <td
                  className="print-fund-scores-flags"
                  data-testid={`print-fund-scores-flags-${row.scheme_id}`}
                >
                  {flags.map((label) => (
                    <span key={label} className="print-fund-scores-chip">
                      {label}
                    </span>
                  ))}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <div style={{ marginTop: "var(--space-2)" }}>
        <ScoreDisclaimer />
      </div>
    </section>
  );
}
