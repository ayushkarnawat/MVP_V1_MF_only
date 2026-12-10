import { formatCompactRupees } from "../../lib/format";
import { goldDashboardCopy } from "./goldDashboardCopy";
import type { GoldTypeSplit } from "./goldDashboard.types";

export interface GoldAllocationDonutProps {
  typeSplit: GoldTypeSplit[];
}

function seriesToken(goldType: string): string {
  switch (goldType) {
    case "sgb":
      return "var(--c6)";
    case "etf":
      return "var(--c2)";
    case "fund":
      return "var(--c1)";
    case "physical":
      return "var(--c3)";
    default:
      return "var(--ui-text-muted)";
  }
}

function legendLabel(goldType: string): string {
  const legend = goldDashboardCopy.allocation.legend;
  if (goldType in legend) {
    return legend[goldType as keyof typeof legend];
  }
  return goldType;
}

export function GoldAllocationDonut({ typeSplit }: GoldAllocationDonutProps) {
  let angle = 0;
  const stops = typeSplit.map((entry) => {
    const pct = Math.max(0, Number(entry.share) * 100);
    const start = angle;
    angle += pct;
    return `${seriesToken(entry.gold_type)} ${start}% ${angle}%`;
  });

  const ringBackground =
    stops.length > 0 ? `conic-gradient(${stops.join(", ")})` : "var(--ui-divider)";

  return (
    <section
      data-testid="gd-dashboard-allocation"
      className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 space-y-4"
    >
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-heading text-base font-bold text-[var(--ui-text)]">
          {goldDashboardCopy.allocation.title}
        </h2>
        <span className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldDashboardCopy.allocation.hint}
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-6">
        <div
          aria-hidden="true"
          className="relative h-28 w-28 shrink-0 rounded-full"
          style={{ background: ringBackground }}
        >
          <div className="absolute inset-6 rounded-full bg-[var(--ui-elevated)]" />
        </div>

        <div className="min-w-0 flex-1 space-y-2">
          {typeSplit.map((entry) => (
            <div
              key={entry.gold_type}
              data-testid="gd-dashboard-allocation-segment"
              data-gold-type={entry.gold_type}
              className="flex items-center justify-between gap-3 text-[length:var(--type-caption-size)]"
            >
              <span className="flex items-center gap-2 text-[var(--ui-text)]">
                <span
                  aria-hidden="true"
                  className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
                  style={{ backgroundColor: seriesToken(entry.gold_type) }}
                />
                <span>{legendLabel(entry.gold_type)}</span>
              </span>
              <span className="font-semibold tabular-nums text-[var(--ui-text)]">
                {formatCompactRupees(entry.value)}
              </span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
