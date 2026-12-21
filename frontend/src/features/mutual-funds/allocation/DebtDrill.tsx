import { formatPercent, formatRupees } from "../../../lib/format";
import { DEBT_TYPE_LABELS, YOUR_DEBT_COPY } from "../mfCopy";
import type { DebtCreditFundRow, DebtLookThrough } from "../types";

const CREDIT_SLOTS = [
  "var(--c2)",
  "var(--c1)",
  "var(--c3)",
  "var(--nt)",
  "var(--c6)",
  "var(--c4)",
  "var(--c5)",
  "var(--c7)",
] as const;

export interface DebtDrillProps {
  data: DebtLookThrough;
  funds?: DebtCreditFundRow[];
  showTitle?: boolean;
}

export function DebtDrill({ data, funds = data.credit_funds, showTitle = true }: DebtDrillProps) {
  const ratings = data.by_rating;
  const barSummary = ratings
    .map(r => `${r.label} ${formatPercent(r.percentage, { digits: 0 })}`)
    .join(", ");

  return (
    <div>
      {showTitle && (
        <h3 className="mb-3 text-base font-semibold text-[var(--ui-text)]">
          {YOUR_DEBT_COPY.drillTitle}
        </h3>
      )}

      <div
        role="img"
        aria-label={barSummary}
        className="flex h-[14px] w-full overflow-hidden rounded-[7px] bg-[var(--ui-divider)]"
      >
        {ratings.map((bucket, idx) => {
          const pct = Math.min(100, Math.max(0, Number(bucket.percentage)));
          const color = CREDIT_SLOTS[idx % CREDIT_SLOTS.length];
          return (
            <span
              key={bucket.key}
              title={bucket.label}
              style={{ width: `${pct}%`, backgroundColor: color }}
              className="block h-full"
            />
          );
        })}
      </div>

      <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-[var(--ui-text)]">
        {ratings.map((bucket, idx) => {
          const color = CREDIT_SLOTS[idx % CREDIT_SLOTS.length];
          return (
            <span
              key={bucket.key}
              data-testid="debt-card-bar"
              className="inline-flex items-center gap-1.5"
            >
              <span
                aria-hidden="true"
                style={{ backgroundColor: color }}
                className="inline-block h-2 w-2 shrink-0 rounded-full"
              />
              <span>{bucket.label}</span>
              <b className="font-semibold tabular-nums">
                {formatPercent(bucket.percentage, { digits: 0 })}
              </b>
            </span>
          );
        })}
      </div>

      {funds && funds.length > 0 && (
        <div className="mt-4 overflow-x-auto">
          <table
            data-testid="debt-drill-table"
            className="w-full border-collapse text-left text-xs"
          >
            <thead>
              <tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
                <th scope="col" className="py-2 pr-3 font-medium">
                  {YOUR_DEBT_COPY.drillHeaders[0]}
                </th>
                <th scope="col" className="px-3 py-2 font-medium">
                  {YOUR_DEBT_COPY.drillHeaders[1]}
                </th>
                <th scope="col" className="px-3 py-2 text-right font-medium">
                  {YOUR_DEBT_COPY.drillHeaders[2]}
                </th>
                <th scope="col" className="py-2 pl-3 text-right font-medium">
                  {YOUR_DEBT_COPY.drillHeaders[3]}
                </th>
              </tr>
            </thead>
            <tbody>
              {funds.map(fund => (
                <tr
                  key={fund.scheme_id}
                  className="border-b border-[var(--ui-divider)] last:border-b-0"
                >
                  <td className="py-2.5 pr-3 font-semibold text-[var(--ui-text)]">
                    {fund.scheme_name}
                  </td>
                  <td className="px-3 py-2.5">
                    <span className="inline-flex items-center rounded-full bg-[var(--ui-card)] px-2 py-0.5 text-[11px] font-medium text-[var(--ui-text-muted)]">
                      {fund.debt_type in DEBT_TYPE_LABELS ? DEBT_TYPE_LABELS[fund.debt_type as keyof typeof DEBT_TYPE_LABELS] : fund.debt_type}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-right tabular-nums text-[var(--ui-text)]">
                    {formatRupees(fund.value)}
                  </td>
                  <td className="py-2.5 pl-3 text-right tabular-nums text-[var(--ui-text)]">
                    {formatPercent(fund.percentage, { digits: 0 })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
