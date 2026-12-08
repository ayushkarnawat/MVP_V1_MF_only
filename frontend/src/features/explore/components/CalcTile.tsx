import { useMemo } from "react";
import { formatCompactRupees } from "@/lib/format";
import { replay } from "../calc/replay";
import { exploreCopy as copy } from "../exploreCopy";
import type { CalcTileProps } from "./CalcTile.props";

const DEFAULT_TILE_SIP = "5000";

export function CalcTile({ series, onOpen }: CalcTileProps) {
  const result = useMemo(() => {
    const firstValid = series.fund.find((p) => p.value !== null);
    if (!firstValid) return null;
    const points = series.fund.map((p) => ({ date: p.date, value: p.value }));
    try {
      return replay(points, {
        mode: "sip",
        amount: DEFAULT_TILE_SIP,
        startMonth: firstValid.date.slice(0, 7),
        dayOfMonth: 5,
        frequency: "monthly",
      });
    } catch (error) {
      // replay throws RangeError on a gap or a null price; the Overview just omits the tile then.
      if (error instanceof RangeError) return null;
      throw error;
    }
  }, [series]);

  if (!result || result.value === null) {
    return null;
  }

  return (
    <div
      data-testid="ex-calc-tile"
      className="flex flex-wrap items-center justify-between gap-[var(--space-3)] rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-3)]"
    >
      <div className="flex flex-col gap-[var(--space-1)]">
        <span className="text-[length:var(--type-caption-size)] leading-[var(--type-caption-line-height)] text-[var(--ui-text-muted)]">
          {copy.calculator.tile}
        </span>
        <span className="font-[family-name:var(--font-display)] text-[length:var(--type-data-large-size)] font-[var(--type-data-large-weight)] leading-[var(--type-data-large-line-height)] text-[var(--ui-text)]">
          {formatCompactRupees(result.value)}
        </span>
        <span className="text-[length:var(--type-caption-size)] leading-[var(--type-caption-line-height)] text-[var(--ui-text-muted)]">
          {copy.calculator.tileInvested.replace("{amount}", formatCompactRupees(result.invested))}
        </span>
      </div>
      <button
        type="button"
        onClick={onOpen}
        className="rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-card)] px-[var(--space-3)] py-[var(--space-1)] text-[length:var(--type-caption-size)] font-[var(--type-body-medium-weight)] text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] transition-colors motion-reduce:transition-none focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
      >
        {copy.calculator.open}
      </button>
    </div>
  );
}
