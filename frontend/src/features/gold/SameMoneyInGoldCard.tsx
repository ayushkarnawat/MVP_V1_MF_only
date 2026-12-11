import { useId } from "react";
import { formatPercent, formatRupees } from "../../lib/format";
import { goldBenchmarkCopy } from "./goldBenchmarkCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";

export interface SameMoneyData {
  invested: string;
  fine_grams: string;
  value: string;
  xirr: string | null;
  excluded_count: number;
}

export interface ThisMonthData {
  gain: string;
  rate_change_pct: string;
}

export interface SameMoneyInGoldCardProps {
  data: SameMoneyData | null;
  familyXirr: string | null;
  thisMonth: ThisMonthData | null;
}

export function SameMoneyInGoldCard({ data, familyXirr, thisMonth }: SameMoneyInGoldCardProps) {
  const sameMoneyTitleId = useId();
  const monthTitleId = useId();

  if (data === null && familyXirr === null && thisMonth === null) {
    return null;
  }

  return (
    <div className="flex flex-col gap-[var(--space-4)]">
      {data !== null && (
        <section
          aria-labelledby={sameMoneyTitleId}
          className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
        >
          <h6
            id={sameMoneyTitleId}
            className="font-[family-name:var(--font-display)] text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)]"
          >
            {goldBenchmarkCopy.sameMoney.title}
          </h6>
          <div className="mt-[var(--space-3)] grid grid-cols-2 gap-[var(--space-3)]">
            {familyXirr !== null && (
              <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-3)]">
                <div className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                  {goldBenchmarkCopy.sameMoney.familyXirr}
                </div>
                <div
                  data-testid="gd-benchmark-family-xirr"
                  className="mt-[var(--space-1)] font-[family-name:var(--font-display)] text-[length:var(--type-data-large-size)] font-bold tabular-nums text-[var(--ui-text)]"
                >
                  {formatPercent(familyXirr, { digits: 2 })}
                </div>
                <div className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                  {goldDashboardCopy.tileSub.allCashFlows}
                </div>
              </div>
            )}
            <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-3)]">
              <div className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                {goldBenchmarkCopy.sameMoney.sameRupees}
              </div>
              <div
                data-testid="gd-benchmark-same-money-xirr"
                className="mt-[var(--space-1)] font-[family-name:var(--font-display)] text-[length:var(--type-data-large-size)] font-bold tabular-nums text-[var(--ui-text)]"
              >
                {data.xirr === null ? goldDashboardCopy.dash : formatPercent(data.xirr)}
              </div>
              <div className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                {goldBenchmarkCopy.sameMoney.sameDates}
              </div>
            </div>
          </div>
          {data.excluded_count > 0 && (
            <p
              data-testid="gd-benchmark-excluded"
              className="mt-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
            >
              {goldBenchmarkCopy.excluded.note.replace("{count}", String(data.excluded_count))}
            </p>
          )}
        </section>
      )}
      {thisMonth !== null && (
        <section
          aria-labelledby={monthTitleId}
          className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
        >
          <h6
            id={monthTitleId}
            className="font-[family-name:var(--font-display)] text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)]"
          >
            {goldBenchmarkCopy.month.title}
          </h6>
          <p
            data-testid="gd-benchmark-this-month"
            className="mt-[var(--space-3)] rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] p-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--ui-text)]"
          >
            {goldBenchmarkCopy.month.up}{" "}
            <strong className="font-bold text-[var(--pos-text)]">{formatRupees(thisMonth.gain)}</strong>{" "}
            {goldBenchmarkCopy.month.mid}{" "}
            {formatPercent(thisMonth.rate_change_pct)}.
          </p>
        </section>
      )}
    </div>
  );
}
