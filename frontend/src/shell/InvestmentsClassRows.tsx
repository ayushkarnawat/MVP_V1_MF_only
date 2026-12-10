import { Link } from "react-router";
import { assetsShellCopy } from "../features/assets-shared/assetsShellCopy";
import { goldCopy } from "../features/gold/goldCopy";
import { bucketColor } from "../features/portfolio/portfolioCopy";
import { realEstateCopy } from "../features/real-estate/realEstateCopy";
import { formatCompactRupees, formatPercent } from "../lib/format";
import { paths } from "./nav/paths";

export interface InvestmentsClassRow {
  key: "gold" | "real_estate";
  value: string;
  share: string;
  invested: string;
  gain: string;
  xirr: string | null;
}

export interface InvestmentsClassRowsProps {
  rows: readonly InvestmentsClassRow[];
}

export function InvestmentsClassRows({ rows }: InvestmentsClassRowsProps) {
  return (
    <>
      {rows.map((row) => {
        const isGold = row.key === "gold";
        const label = isGold ? goldCopy.title : realEstateCopy.title;
        const href = isGold ? paths.gold() : paths.realEstate();

        return (
          <tr
            key={row.key}
            className="border-b border-[var(--ui-divider)] text-[13px] text-[var(--ui-text)]"
          >
            <td className="px-2.5 py-[var(--space-3)]">
              <span className="inline-flex items-center">
                <span
                  aria-hidden="true"
                  className="mr-[var(--space-2)] inline-block h-[9px] w-[9px] shrink-0 rounded-full"
                  style={{ backgroundColor: bucketColor(label) }}
                />
                <Link
                  to={href}
                  className="font-bold text-[var(--ui-text)] hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                >
                  {label}
                </Link>
                {isGold ? (
                  <span className="ml-[var(--space-2)] inline-flex items-center rounded-full bg-[var(--info-bg)] px-2.5 py-0.5 text-[10.5px] font-bold text-[var(--info-text)]">
                    {assetsShellCopy.rows.new}
                  </span>
                ) : (
                  <span className="ml-[var(--space-2)] text-xs text-[var(--ui-text-muted)]">
                    {assetsShellCopy.rows.netOfLoans}
                  </span>
                )}
              </span>
            </td>
            <td className="px-2.5 py-[var(--space-3)] text-right">
              {formatCompactRupees(row.value)}
            </td>
            <td className="px-2.5 py-[var(--space-3)] text-right">
              {formatPercent(row.share)}
            </td>
            <td className="px-2.5 py-[var(--space-3)] text-right">
              {formatCompactRupees(row.invested)}
            </td>
            <td className="px-2.5 py-[var(--space-3)] text-right text-[var(--pos-text)]">
              {formatCompactRupees(row.gain)}
            </td>
            <td className="px-2.5 py-[var(--space-3)] text-right">
              {row.xirr === null ? (
                <span className="text-[var(--ui-text-muted)]">{assetsShellCopy.rows.noXirr}</span>
              ) : (
                formatPercent(row.xirr)
              )}
            </td>
          </tr>
        );
      })}
    </>
  );
}
