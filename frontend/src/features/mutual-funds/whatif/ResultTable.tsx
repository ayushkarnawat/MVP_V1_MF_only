import { compareDecimalStrings } from "../../../lib/decimal";
import { formatPercent, formatRupees } from "../../../lib/format";
import { WHAT_IF_COPY } from "./whatIfCopy";
import type { CompareRow } from "./whatIfTypes";

function formatSignedRupees(value: string): string {
  const cmp = compareDecimalStrings(value, "0");
  if (cmp > 0) return `+${formatRupees(value)}`;
  if (cmp < 0) return formatRupees(value).replace(/^-/, "−");
  return formatRupees(value);
}

export function ResultTable({ rows }: { rows: CompareRow[] }) {
  return (
    <div className="wi-table-wrap">
      <table data-testid="mf-wi-result-table" className="wi-table">
        <thead>
          <tr>
            <th aria-label="Metric" />
            {WHAT_IF_COPY.compareHeaders.map(header => (
              <th key={header} className="r">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => {
            const isReturnRow = row.label === WHAT_IF_COPY.yearlyReturn;
            const isAfterTax = row.label === WHAT_IF_COPY.afterTax || index === rows.length - 1;

            const keepText = isReturnRow
              ? formatPercent(row.keep, { digits: 1 })
              : formatRupees(row.keep);
            const switchText = isReturnRow
              ? formatPercent(row.switch, { digits: 1 })
              : formatRupees(row.switch);
            const diffText = isReturnRow
              ? formatPercent(row.difference, { digits: 1, signed: true })
              : formatSignedRupees(row.difference);

            return (
              <tr
                key={row.label}
                data-testid={isAfterTax ? "mf-wi-after-tax-row" : "mf-wi-result-row"}
                style={isAfterTax ? { background: "var(--pos-bg)" } : undefined}
              >
                <td className={isAfterTax ? "wi-b6" : undefined}>{row.label}</td>
                <td className="r wi-num">{keepText}</td>
                <td className="r wi-num">{switchText}</td>
                <td className="r wi-num wi-b6">{diffText}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
