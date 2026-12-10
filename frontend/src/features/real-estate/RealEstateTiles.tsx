import { formatCompactRupees, formatPercent } from "../../lib/format";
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
      value: copy.missingDash,
      missingTitle: copy.notAvailable,
    },
    {
      label: copy.oldestValuationLabel,
      value: copy.missingDash,
      missingTitle: copy.notAvailable,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {items.map(item => (
        <div
          key={item.label}
          data-testid="re-dashboard-tile"
          className={
            "flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)] " +
            (item.hero ? "sm:col-span-2" : "")
          }
        >
          <div
            data-testid="re-dashboard-tile-label"
            className="font-body text-xs font-medium text-[var(--ui-text-muted)]"
          >
            {item.label}
          </div>
          <div
            data-testid="re-dashboard-tile-value"
            title={item.missingTitle}
            className={
              "mt-1 font-heading font-semibold " +
              (item.hero ? "text-2xl " : "text-xl ") +
              (item.tone === "pos" ? "text-[var(--pos-text)]" : "text-[var(--ui-text)]")
            }
          >
            {item.value}
          </div>
          {item.subline && (
            <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">{item.subline}</div>
          )}
        </div>
      ))}
    </div>
  );
}
