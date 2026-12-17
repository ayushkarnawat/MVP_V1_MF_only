import { formatPercent, formatRupees } from "../../lib/format";
import { goldCopy } from "./goldCopy";
import { goldPastCopy } from "./goldPastCopy";
import type { GoldHoldingView, GoldPastResponse } from "./types";

export interface PastHoldingsTabProps {
  data: Omit<GoldPastResponse, "holdings"> & {
    holdings: Array<
      Omit<GoldHoldingView, "gold_type" | "status"> & {
        gold_type: string;
        status: string;
      }
    >;
  };
}

export function PastHoldingsTab({ data }: PastHoldingsTabProps) {
  return (
    <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
      {data.holdings.length === 0 ? (
        <p data-testid="gd-past-empty" className="text-sm text-[var(--ui-text-muted)]">
          {goldPastCopy.past.empty}
        </p>
      ) : (
        <table className="w-full border-collapse text-left" aria-label={goldCopy.pastHoldings}>
          <thead>
            <tr className="border-b border-[var(--ui-divider)]">
              {goldPastCopy.past.columns.map((column, index) => (
                <th
                  key={column}
                  scope="col"
                  className={
                    "px-[var(--space-3)] py-[var(--space-2)] font-heading text-xs font-semibold uppercase tracking-wider text-[var(--ui-text-muted)] first:pl-0 last:pr-0 " +
                    (index >= 3 ? "text-right" : "text-left")
                  }
                >
                  {column}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.holdings.map((holding) => (
              <tr key={holding.id} className="border-b border-[var(--ui-divider)] last:border-b-0">
                <td className="py-[var(--space-3)] pr-[var(--space-3)] font-bold text-[var(--ui-text)]">
                  <b>{holding.name}</b>
                </td>
                <td className="px-[var(--space-3)] py-[var(--space-3)] text-[var(--ui-text-muted)]">
                  {holding.owners.map((owner) => owner.name).join(", ")}
                </td>
                <td className="px-[var(--space-3)] py-[var(--space-3)] text-[var(--ui-text)]">
                  {goldPastCopy.past.noValue}
                </td>
                <td className="px-[var(--space-3)] py-[var(--space-3)] text-right tabular-nums text-[var(--ui-text)]">
                  {formatRupees(holding.invested)}
                </td>
                <td className="px-[var(--space-3)] py-[var(--space-3)] text-right text-[var(--ui-text)]">
                  {goldPastCopy.past.noValue}
                </td>
                <td className="px-[var(--space-3)] py-[var(--space-3)] text-right tabular-nums text-[var(--pos-text)]">
                  {formatRupees(holding.gain)}
                </td>
                <td className="py-[var(--space-3)] pl-[var(--space-3)] text-right tabular-nums text-[var(--ui-text)]">
                  {formatPercent(holding.xirr)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
