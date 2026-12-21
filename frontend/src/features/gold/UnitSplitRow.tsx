import {
  formatDate,
  formatIndianInteger,
  formatRupees,
} from "../../lib/format";
import { goldCopy } from "./goldCopy";
import { goldPhysicalCopy } from "./goldPhysicalCopy";

export interface UnitSplitRowItem {
  date: string;
  label: string;
  units: string;
  price: string | null;
  amount: string | null;
  note?: string;
}

export interface UnitSplitData {
  banner: string;
  rows: UnitSplitRowItem[];
  total_units: string;
  average_price: string;
  total_amount: string;
}

export interface UnitSplitRowProps {
  data: UnitSplitData;
  onReport: () => void;
}

function formatUnitsCount(raw: string): string {
  const s = raw.trim();
  const sign = s.startsWith("+") || s.startsWith("-") ? s[0] : "";
  const digits = sign ? s.slice(1) : s;
  if (!/^\d+$/.test(digits)) return raw;
  return `${sign}${formatIndianInteger(BigInt(digits))}`;
}

function formatRupeesWithPaise(value: string): string {
  const s = value.trim();
  const match = s.match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return goldPhysicalCopy.split.noValue;
  const isNegative = match[1] === "-";
  const intPartStr = match[2];
  const fracPartStr = match[3] ?? "";
  let paise =
    BigInt(intPartStr) * 100n +
    BigInt(fracPartStr.slice(0, 2).padEnd(2, "0"));
  if ((fracPartStr[2] ?? "0") >= "5") paise += 1n;
  if (paise === 0n) return "₹0.00";
  const whole = formatIndianInteger(paise / 100n);
  const frac = (paise % 100n).toString().padStart(2, "0");
  return `${isNegative ? "-" : ""}₹${whole}.${frac}`;
}

export function UnitSplitRow({ data, onReport }: UnitSplitRowProps) {
  return (
    <section className="space-y-[var(--space-3)]">
      <div
        role="status"
        data-testid="gd-split-banner"
        className="flex items-center justify-between gap-[var(--space-3)] rounded-[var(--radius-md)] bg-[var(--info-bg)] px-[var(--space-4)] py-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--info-text)]"
      >
        <span className="flex-1">{data.banner}</span>
        <button
          type="button"
          onClick={onReport}
          className="shrink-0 whitespace-nowrap font-bold focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
        >
          {goldCopy.todoCopy.splitHelp}
        </button>
      </div>

      <div className="overflow-x-auto rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)]">
        <table
          aria-label={goldPhysicalCopy.split.tableName}
          className="w-full border-collapse text-left text-[length:var(--type-caption-size)]"
        >
          <thead>
            <tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
              {goldPhysicalCopy.split.columns.map((col, idx) => (
                <th
                  key={col}
                  scope="col"
                  className={`px-[var(--space-3)] py-[var(--space-2)] font-semibold ${
                    idx >= 2 ? "text-right" : ""
                  }`}
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.rows.map((row, index) => {
              const isAdjusted = Boolean(row.note);
              return (
                <tr
                  key={`${row.date}-${index}`}
                  data-testid={isAdjusted ? "gd-split-row" : undefined}
                  className={`border-b border-[var(--ui-divider)] ${
                    isAdjusted ? "bg-[var(--info-bg)]" : ""
                  }`}
                >
                  <td className="px-[var(--space-3)] py-[var(--space-2)] text-[var(--ui-text)]">
                    {formatDate(row.date)}
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)] text-[var(--ui-text)]">
                    {isAdjusted ? (
                      <>
                        <div className="flex flex-wrap items-center gap-[var(--space-2)]">
                          <strong className="font-bold">{row.label}</strong>
                          <span className="inline-flex items-center rounded-full bg-[var(--info-bg)] px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-bold text-[var(--info-text)]">
                            {goldPhysicalCopy.split.adjustedChip}
                          </span>
                        </div>
                        <div className="text-[var(--ui-text-muted)]">
                          {row.note}
                        </div>
                      </>
                    ) : (
                      row.label
                    )}
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums text-[var(--ui-text)]">
                    {isAdjusted ? (
                      <strong className="font-bold">
                        {formatUnitsCount(row.units)}
                      </strong>
                    ) : (
                      formatUnitsCount(row.units)
                    )}
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums text-[var(--ui-text)]">
                    {row.price !== null
                      ? formatRupeesWithPaise(row.price)
                      : goldPhysicalCopy.split.noValue}
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums text-[var(--ui-text)]">
                    {row.amount !== null
                      ? formatRupees(row.amount)
                      : goldPhysicalCopy.split.noValue}
                  </td>
                </tr>
              );
            })}
          </tbody>
          <tfoot>
            <tr className="font-bold text-[var(--ui-text)]">
              <td className="px-[var(--space-3)] py-[var(--space-2)]">
                {goldPhysicalCopy.split.total}
              </td>
              <td />
              <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums">
                {formatUnitsCount(data.total_units)}
              </td>
              <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums">
                {`${formatRupeesWithPaise(data.average_price)} ${goldPhysicalCopy.split.avg}`}
              </td>
              <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums">
                {formatRupees(data.total_amount)}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </section>
  );
}
