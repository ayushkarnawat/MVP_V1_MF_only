import { formatCompactRupees, formatGrams, formatPercent, formatRupees } from "../../lib/format";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { goldCopy } from "./goldCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";
import type { GoldTilesData } from "./goldDashboard.types";

export interface GoldTilesProps {
  tiles: GoldTilesData;
  holdingsCount?: number;
  sgbCount?: number;
}

interface TileItem {
  label: string;
  value: string;
  nullTitle?: string;
  sub?: string;
  isHero?: boolean;
  valueTone?: "pos" | "neg";
}

function formatHoldingsCount(count: number): string {
  return `${count} ${count === 1 ? assetsSharedCopy.holding : assetsSharedCopy.holdings}`;
}

function formatMaturityMonth(iso: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(iso));
}

export function GoldTiles({ tiles, holdingsCount, sgbCount }: GoldTilesProps) {
  const excludedCount = tiles.excluded_count;
  const withCostCount = holdingsCount !== undefined ? Math.max(0, holdingsCount - excludedCount) : undefined;

  const totalValueSub =
    holdingsCount !== undefined
      ? excludedCount > 0
        ? `${formatHoldingsCount(holdingsCount)} · ${goldDashboardCopy.tileSub.includesWithoutCost.replace("{count}", String(excludedCount))}`
        : formatHoldingsCount(holdingsCount)
      : undefined;

  const investedSub =
    holdingsCount !== undefined
      ? excludedCount > 0 && withCostCount !== undefined
        ? `${formatHoldingsCount(withCostCount)} ${goldDashboardCopy.tileSub.withCost}`
        : formatHoldingsCount(holdingsCount)
      : undefined;

  const xirrSub =
    excludedCount > 0 && withCostCount !== undefined
      ? `${formatHoldingsCount(withCostCount)} ${goldDashboardCopy.tileSub.withCost}`
      : goldDashboardCopy.tileSub.allCashFlows;

  const sgbSub =
    sgbCount !== undefined
      ? `${sgbCount} ${goldDashboardCopy.filters.sgb} ${sgbCount === 1 ? assetsSharedCopy.holding : assetsSharedCopy.holdings}`
      : undefined;

  const items: TileItem[] = [
    {
      label: goldCopy.tiles[0],
      value: tiles.total_value == null ? goldDashboardCopy.dash : formatCompactRupees(tiles.total_value),
      nullTitle: tiles.total_value == null ? goldDashboardCopy.unavailable.price : undefined,
      sub: totalValueSub,
      isHero: true,
    },
    {
      label: goldCopy.tiles[1],
      value: tiles.invested == null ? goldDashboardCopy.dash : formatCompactRupees(tiles.invested),
      nullTitle: tiles.invested == null ? goldDashboardCopy.todo.noValueTitle : undefined,
      sub: investedSub,
    },
    {
      label: goldCopy.tiles[2],
      value: tiles.profit_loss == null ? goldDashboardCopy.dash : formatCompactRupees(tiles.profit_loss),
      nullTitle: tiles.profit_loss == null ? goldDashboardCopy.todo.noValueTitle : undefined,
      valueTone:
        tiles.profit_loss != null
          ? tiles.profit_loss.trim().startsWith("-")
            ? "neg"
            : "pos"
          : undefined,
    },
    {
      label: goldCopy.tiles[3],
      value: tiles.xirr == null ? goldDashboardCopy.dash : formatPercent(tiles.xirr, { digits: 2 }),
      nullTitle: tiles.xirr == null ? goldDashboardCopy.todo.noValueTitle : undefined,
      sub: xirrSub,
    },
    {
      label: goldCopy.tiles[4],
      value: tiles.gold_quantity == null ? goldDashboardCopy.dash : formatGrams(tiles.gold_quantity),
      nullTitle: tiles.gold_quantity == null ? goldDashboardCopy.unavailable.price : undefined,
      sub: goldDashboardCopy.tileSub.fineEquivalent,
    },
    {
      label: goldCopy.tiles[5],
      value:
        tiles.sgb_interest_received == null
          ? goldDashboardCopy.dash
          : formatRupees(tiles.sgb_interest_received),
      nullTitle: tiles.sgb_interest_received == null ? goldDashboardCopy.todo.noValueTitle : undefined,
      sub: sgbSub,
    },
    {
      label: goldCopy.tiles[6],
      value:
        tiles.share_of_tracked_wealth == null
          ? goldDashboardCopy.dash
          : formatPercent(tiles.share_of_tracked_wealth, { digits: 1 }),
      nullTitle: tiles.share_of_tracked_wealth == null ? goldDashboardCopy.todo.noValueTitle : undefined,
    },
    {
      label: goldCopy.tiles[7],
      value:
        tiles.next_sgb_maturity == null
          ? goldDashboardCopy.dash
          : formatMaturityMonth(tiles.next_sgb_maturity),
      nullTitle: tiles.next_sgb_maturity == null ? goldDashboardCopy.todo.noValueTitle : undefined,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {items.map((item) => {
        const valueColorClass = item.isHero
          ? "text-[var(--ui-on-green)]"
          : item.valueTone === "pos"
            ? "text-[var(--pos-text)]"
            : item.valueTone === "neg"
              ? "text-[var(--neg-text)]"
              : "text-[var(--ui-text)]";

        return (
          <div
            key={item.label}
            data-testid="gd-dashboard-tile"
            className={`rounded-[var(--radius-md)] border p-4 space-y-1 ${
              item.isHero
                ? "border-transparent bg-[var(--pos)] text-[var(--ui-on-green)]"
                : "border-[var(--ui-border)] bg-[var(--ui-card)] text-[var(--ui-text)]"
            }`}
          >
            <div
              data-testid="gd-dashboard-tile-label"
              className={`text-[length:var(--type-caption-size)] font-medium ${
                item.isHero ? "text-[var(--ui-on-green)] opacity-90" : "text-[var(--ui-text-muted)]"
              }`}
            >
              {item.label}
            </div>
            <div
              data-testid="gd-dashboard-tile-value"
              title={item.nullTitle}
              aria-label={item.nullTitle}
              className={`font-heading text-[length:var(--type-data-large-size)] font-bold tabular-nums ${valueColorClass}`}
            >
              {item.value}
            </div>
            {item.sub && (
              <div
                className={`text-[length:var(--type-caption-size)] ${
                  item.isHero ? "text-[var(--ui-on-green)] opacity-85" : "text-[var(--ui-text-muted)]"
                }`}
              >
                {item.sub}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
