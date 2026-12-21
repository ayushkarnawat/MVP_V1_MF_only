import { useId } from "react";
import { formatDate, formatPercent, formatRupees } from "../../lib/format";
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
  direction?: "up" | "down" | "flat";
  rate_direction?: "up" | "down" | "flat";
  history_since?: string;
  one_year_pct?: string | number | null;
}

function unsignedStr(raw: string): string {
  return raw.trim().replace(/^[+-]/, "");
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
      {thisMonth !== null && (() => {
        const gainDir =
          thisMonth.direction ??
          (thisMonth.gain.trim().startsWith("-")
            ? "down"
            : Number(thisMonth.gain) === 0
              ? "flat"
              : "up");
        const rateDir =
          thisMonth.rate_direction ??
          (thisMonth.rate_change_pct.trim().startsWith("-")
            ? "down"
            : Number(thisMonth.rate_change_pct) === 0
              ? "flat"
              : "up");
        const lead =
          gainDir === "down"
            ? goldBenchmarkCopy.month.down
            : gainDir === "flat"
              ? goldBenchmarkCopy.month.flat
              : goldBenchmarkCopy.month.up;
        const mid =
          rateDir === "down"
            ? goldBenchmarkCopy.month.midDown
            : rateDir === "flat"
              ? goldBenchmarkCopy.month.midFlat
              : goldBenchmarkCopy.month.mid;
        const amountTone =
          gainDir === "down"
            ? "text-[var(--neg-text)]"
            : gainDir === "flat"
              ? "text-[var(--ui-text)]"
              : "text-[var(--pos-text)]";

        return (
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
              {lead}{" "}
              <strong className={`font-bold ${amountTone}`}>
                {formatRupees(unsignedStr(thisMonth.gain))}
              </strong>{" "}
              {mid}{" "}
              {formatPercent(unsignedStr(thisMonth.rate_change_pct))}
              {thisMonth.one_year_pct === null && thisMonth.history_since
                ? ` (${goldBenchmarkCopy.month.since.replace("{date}", formatDate(thisMonth.history_since))})`
                : ""}
              .
            </p>
          </section>
        );
      })()}
    </div>
  );
}
