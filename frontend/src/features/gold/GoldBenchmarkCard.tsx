import { useId } from "react";
import { formatPercent } from "../../lib/format";
import { goldBenchmarkCopy } from "./goldBenchmarkCopy";

export type BenchmarkPeriod = "1Y" | "3Y" | "5Y" | "10Y";

const PERIOD_ORDER: readonly BenchmarkPeriod[] = ["1Y", "3Y", "5Y", "10Y"];

export interface GoldBenchmarkCardProps {
  returns: Partial<Record<BenchmarkPeriod, string>>;
}

export function GoldBenchmarkCard({ returns }: GoldBenchmarkCardProps) {
  const titleId = useId();
  const presentKeys = PERIOD_ORDER.filter((key) => returns[key] !== undefined);
  if (presentKeys.length === 0) return null;

  return (
    <section
      aria-labelledby={titleId}
      className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
    >
      <div className="flex items-center justify-between gap-[var(--space-2)]">
        <h6
          id={titleId}
          className="font-[family-name:var(--font-display)] text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)]"
        >
          {goldBenchmarkCopy.benchmark.title}
        </h6>
        <span className="inline-flex items-center whitespace-nowrap rounded-full bg-[var(--info-bg)] px-[var(--space-2)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-bold text-[var(--info-text)]">
          {goldBenchmarkCopy.benchmark.badge}
        </span>
      </div>
      <table aria-labelledby={titleId} className="mt-[var(--space-3)] w-full text-[length:var(--type-caption-size)]">
        <tbody>
          {presentKeys.map((key) => {
            const value = returns[key] as string;
            return (
              <tr
                key={key}
                data-testid={"gd-benchmark-" + key}
                className="border-b border-[var(--ui-divider)] last:border-b-0"
              >
                <td className="py-[var(--space-2)] text-[var(--ui-text)]">
                  {goldBenchmarkCopy.benchmark.rows[key]}
                </td>
                <td className="py-[var(--space-2)] text-right tabular-nums">
                  <span className="font-bold text-[var(--ui-text)]">
                    {formatPercent(value, { digits: 2 })}
                  </span>
                  {key !== "1Y" && (
                    <span className="ml-[var(--space-1)] text-[var(--ui-text-muted)]">
                      {goldBenchmarkCopy.benchmark.perYear}
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="mt-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
        {goldBenchmarkCopy.benchmark.note}
      </p>
    </section>
  );
}
