import { sumDecimalStrings, toPercentString } from "../../lib/decimal";
import { formatCompactRupees, formatPercent } from "../../lib/format";
import { goldDashboardCopy } from "./goldDashboardCopy";
import type { GoldTypeSplit } from "./goldDashboard.types";

export interface GoldAllocationDonutProps {
  typeSplit: GoldTypeSplit[];
}

const TYPE_ORDER: readonly string[] = ["sgb", "etf", "fund", "physical"];

function seriesToken(goldType: string): string {
  switch (goldType) {
    case "sgb":
      return "var(--c6)";
    case "etf":
      return "var(--color-warning)";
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
  const sortedSplit = [...typeSplit].sort((a, b) => {
    const ai = TYPE_ORDER.indexOf(a.gold_type);
    const bi = TYPE_ORDER.indexOf(b.gold_type);
    return (ai === -1 ? TYPE_ORDER.length : ai) - (bi === -1 ? TYPE_ORDER.length : bi);
  });

  let angle = 0;
  const stops = sortedSplit.map((entry) => {
    const pct = Math.max(0, Number(entry.share) * 100);
    const start = angle;
    angle += pct;
    return `${seriesToken(entry.gold_type)} ${start}% ${angle}%`;
  });

  const ringBackground =
    stops.length > 0 ? `conic-gradient(${stops.join(", ")})` : "var(--ui-divider)";

  const paperShares = sortedSplit.filter((e) => e.gold_type !== "physical").map((e) => e.share);
  const physicalShares = sortedSplit.filter((e) => e.gold_type === "physical").map((e) => e.share);
  const showInsight = sortedSplit.length > 1;
  const paperPct = showInsight
    ? formatPercent(toPercentString(sumDecimalStrings(paperShares)), { digits: 0 })
    : null;
  const physicalPct = showInsight
    ? formatPercent(toPercentString(sumDecimalStrings(physicalShares)), { digits: 0 })
    : null;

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
          {sortedSplit.map((entry) => (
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

      {showInsight && paperPct && physicalPct && (
        <p className="rounded-[var(--radius-md)] bg-[var(--ui-card)] px-3 py-2.5 text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldDashboardCopy.allocation.insight
            .replace("{paper}", paperPct)
            .replace("{physical}", physicalPct)}
        </p>
      )}
    </section>
  );
}
