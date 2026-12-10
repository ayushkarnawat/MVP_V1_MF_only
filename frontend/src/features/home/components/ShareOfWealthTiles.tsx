import { Info } from "lucide-react";
import { formatLegendPercent } from "../allocationCopy";
import { allocationGreCopy } from "../allocationGreCopy";
import { formatCompactRupees } from "../homeFormat";
import type { ShareOfWealthTilesProps } from "./ShareOfWealthTiles.props";

export function ShareOfWealthTiles({ data }: ShareOfWealthTilesProps) {
  const goldRow = data.classes.find((row) => row.key === "gold");
  const realEstateRow = data.classes.find((row) => row.key === "real_estate");
  const roughNote =
    data.rough_entry_count > 0
      ? data.footnotes.find((note) => note.startsWith("includes"))
      : undefined;

  return (
    <div>
      <div role="list" className="grid grid-cols-3 gap-[var(--space-3)]">
        {goldRow ? (
          <div
            role="listitem"
            className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
          >
            <div className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
              {allocationGreCopy.tiles.gold}
            </div>
            <div className="mt-[var(--space-1)] font-[family-name:var(--type-data-large-font)] text-[length:var(--type-data-large-size)] font-semibold leading-[var(--type-data-large-line-height)] text-[var(--ui-text)]">
              {formatLegendPercent(goldRow.percentage)}
            </div>
            <div className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
              {allocationGreCopy.tiles.trackedWealth
                .replace("{value}", formatCompactRupees(goldRow.value))
                .replace("{total}", formatCompactRupees(data.tracked_wealth))}
            </div>
          </div>
        ) : null}

        {realEstateRow ? (
          <div
            role="listitem"
            className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
          >
            <div className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
              {allocationGreCopy.tiles.realEstate}
            </div>
            <div className="mt-[var(--space-1)] font-[family-name:var(--type-data-large-font)] text-[length:var(--type-data-large-size)] font-semibold leading-[var(--type-data-large-line-height)] text-[var(--ui-text)]">
              {formatLegendPercent(realEstateRow.percentage)}
            </div>
            <div className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
              {allocationGreCopy.tiles.netOfLoans}
            </div>
          </div>
        ) : null}

        <div
          role="listitem"
          className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]"
        >
          <div className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
            {allocationGreCopy.tiles.notTracked}
          </div>
          <div className="mt-[var(--space-1)] font-[family-name:var(--type-data-large-font)] text-[length:var(--type-data-large-size)] font-semibold leading-[var(--type-data-large-line-height)] text-[var(--ui-text)]">
            {allocationGreCopy.tiles.notTrackedClasses}
          </div>
          <div className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
            {allocationGreCopy.tiles.notTrackedHint}
          </div>
        </div>
      </div>

      {data.footnotes.length > 0 ? (
        <div
          role="note"
          className="mt-[var(--space-3)] flex items-start gap-[var(--space-2)] rounded-[var(--radius-md)] bg-[var(--info-bg)] p-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--info-text)]"
        >
          <Info aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{allocationGreCopy.tiles.footnote}</span>
        </div>
      ) : null}

      {roughNote ? (
        <p className="mt-[var(--space-2)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {roughNote}
        </p>
      ) : null}
    </div>
  );
}
