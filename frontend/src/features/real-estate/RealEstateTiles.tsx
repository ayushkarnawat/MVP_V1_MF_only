import { formatCompactRupees, formatDate, formatPercent } from "../../lib/format";
import { realEstateCopy } from "./realEstateCopy";
import { realEstateDashboardCopy as copy } from "./realEstateDashboardCopy";
import type { DashboardTiles } from "./RealEstateDashboardPage.props";

export interface RealEstateTilesProps {
  tiles: DashboardTiles;
}

interface TileItem {
  label: string;
  value: string;
  subline?: string;
  tone?: "pos" | "default";
  hero?: boolean;
  missingTitle?: string;
}

function moneyTileValue(raw: string | null): { text: string; missingTitle?: string } {
  if (raw === null) {
    return { text: copy.missingDash, missingTitle: copy.notAvailable };
  }
  return { text: formatCompactRupees(raw) };
}

export function RealEstateTiles({ tiles }: RealEstateTilesProps) {
  const current = moneyTileValue(tiles.current_value);
  const loans = moneyTileValue(tiles.loans);
  const net = moneyTileValue(tiles.net_value);
  const rent = moneyTileValue(tiles.annual_rent);
  const invested = moneyTileValue(tiles.invested);
  const appreciation =
    tiles.appreciation_pct === null
      ? { text: copy.missingDash, missingTitle: copy.notAvailable }
      : { text: formatPercent(tiles.appreciation_pct, { digits: 1 }) };

  const items: TileItem[] = [
    {
      label: realEstateCopy.tiles[0],
      value: current.text,
      missingTitle: current.missingTitle,
      hero: true,
    },
    {
      label: realEstateCopy.tiles[1],
      value: loans.text,
      missingTitle: loans.missingTitle,
    },
    {
      label: realEstateCopy.tiles[2],
      value: net.text,
      missingTitle: net.missingTitle,
      subline: copy.netFlows,
      tone: net.missingTitle ? "default" : "pos",
    },
    {
      label: realEstateCopy.tiles[3],
      value: rent.text,
      missingTitle: rent.missingTitle,
    },
    {
      label: realEstateCopy.tiles[4],
      value: invested.text,
      missingTitle: invested.missingTitle,
      subline: copy.investedIncl,
    },
    {
      label: copy.appreciationLabel,
      value: appreciation.text,
      missingTitle: appreciation.missingTitle,
      tone: appreciation.missingTitle ? "default" : "pos",
    },
    {
      label: copy.shareOfWealthLabel,
      value:
        tiles.share_of_tracked_wealth_pct != null
          ? formatPercent(tiles.share_of_tracked_wealth_pct, { digits: 1 })
          : copy.missingDash,
      missingTitle: tiles.share_of_tracked_wealth_pct != null ? undefined : copy.notAvailable,
    },
    {
      label: copy.oldestValuationLabel,
      value:
        tiles.oldest_valuation_date != null
          ? formatDate(tiles.oldest_valuation_date) !== "—"
            ? formatDate(tiles.oldest_valuation_date)
            : tiles.oldest_valuation_date
          : copy.missingDash,
      missingTitle: tiles.oldest_valuation_date != null ? undefined : copy.notAvailable,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {items.map((item, index) => {
        const isLastWide = index === items.length - 1 && !item.hero;
        return (
          <div
            key={item.label}
            data-testid="re-dashboard-tile"
            className={
              "flex flex-col rounded-[var(--radius-lg)] border p-4 shadow-[var(--shadow-sm)] " +
              (item.hero
                ? "border-[var(--info-border)] bg-[linear-gradient(150deg,var(--info-bg),var(--ui-elevated)_78%)] sm:col-span-2 lg:row-span-2 "
                : "border-[var(--ui-border)] bg-[var(--ui-elevated)] ") +
              (isLastWide ? "sm:col-span-2" : "")
            }
          >
            <div
              data-testid="re-dashboard-tile-label"
              className={
                "font-heading text-[11px] font-bold uppercase tracking-wider " +
                (item.hero ? "text-[var(--info-text)]" : "text-[var(--ui-text-muted)]")
              }
            >
              {item.label}
            </div>
            <div
              data-testid="re-dashboard-tile-value"
              title={item.missingTitle}
              className={
                "font-heading " +
                (item.hero ? "mt-2.5 text-3xl font-bold sm:text-4xl " : "mt-2 text-xl font-semibold ") +
                (item.tone === "pos" ? "text-[var(--pos-text)]" : "text-[var(--ui-text)]")
              }
            >
              {item.value}
            </div>
            {item.subline && (
              <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">{item.subline}</div>
            )}
          </div>
        );
      })}
    </div>
  );
}
