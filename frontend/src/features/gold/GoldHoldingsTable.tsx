import { formatCompactRupees, formatGrams, formatIndianInteger, formatPercent } from "../../lib/format";
import { StatusChip } from "../assets-shared/StatusChip";
import { goldCopy } from "./goldCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";
import type { GoldHolding, GoldTilesData } from "./goldDashboard.types";

export interface GoldHoldingsTableProps {
  holdings: GoldHolding[];
  tiles: GoldTilesData;
  showFamilyTotal: boolean;
  isStale?: boolean;
  onOpenHolding: (id: string) => void;
}

function formatUnits(value: string): string {
  const trimmed = value.trim();
  const intStr = trimmed.split(".")[0] || "0";
  const sign = intStr.startsWith("-") ? "-" : "";
  const digits = sign ? intStr.slice(1) : intStr;
  return `${sign}${formatIndianInteger(BigInt(digits || "0"))} ${goldDashboardCopy.units}`;
}

function holdingTypeHint(holding: GoldHolding): string {
  if (holding.entry_precision === "rough") {
    return goldDashboardCopy.hint.physicalRough;
  }
  if (holding.cost_basis_kind === "gift_or_inheritance") {
    return goldDashboardCopy.hint.physicalGift;
  }
  const filters = goldDashboardCopy.filters;
  if (holding.gold_type in filters && holding.gold_type !== "label" && holding.gold_type !== "all") {
    return filters[holding.gold_type as keyof typeof filters];
  }
  return holding.gold_type;
}

function formatHoldingQty(holding: GoldHolding): string {
  if (holding.gold_type === "etf" || holding.gold_type === "fund") {
    return formatUnits(holding.quantity);
  }
  if (holding.entry_precision === "rough") {
    return `${goldDashboardCopy.about} ${formatGrams(holding.quantity)}`;
  }
  return formatGrams(holding.quantity);
}

export function GoldHoldingsTable({
  holdings,
  tiles,
  showFamilyTotal,
  isStale,
  onOpenHolding,
}: GoldHoldingsTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-[length:var(--type-caption-size)]">
        <thead>
          <tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
            {goldCopy.columns.map((col, idx) => (
              <th
                key={col}
                scope="col"
                className={`whitespace-nowrap px-2 py-2 font-bold uppercase tracking-wider ${idx >= 2 ? "text-right" : ""}`}
              >
                {col}
              </th>
            ))}
            <th scope="col" className="px-2 py-2" />
          </tr>
        </thead>
        <tbody>
          {holdings.map((holding) => {
            const returnColor =
              holding.return_pct == null
                ? "text-[var(--ui-text)]"
                : holding.return_pct.trim().startsWith("-")
                  ? "text-[var(--neg-text)]"
                  : "text-[var(--pos-text)]";

            return (
              <tr
                key={holding.id}
                data-testid="gd-dashboard-holding"
                onClick={() => onOpenHolding(holding.id)}
                className="cursor-pointer border-b border-[var(--ui-divider)] transition-colors hover:bg-[var(--ui-row-hover)]"
              >
                <td className="px-2 py-2.5">
                  <button
                    type="button"
                    className="text-left font-bold text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                  >
                    {holding.name}
                  </button>
                  <div className="text-[var(--ui-text-muted)]">
                    {holdingTypeHint(holding)}
                    {holding.making_charge_pct != null && (
                      <span>
                        {" · "}
                        {formatPercent(String(holding.making_charge_pct))}{" "}
                        {goldDashboardCopy.makingCharge}
                      </span>
                    )}
                  </div>
                </td>
                <td className="whitespace-nowrap px-2 py-2.5 text-[var(--ui-text-muted)]">
                  <div className="flex flex-col">
                    {holding.owners.map((owner) => (
                      <span key={owner.member_id}>{owner.name}</span>
                    ))}
                  </div>
                </td>
                <td className="whitespace-nowrap px-2 py-2.5 text-right tabular-nums text-[var(--ui-text)]">
                  {formatHoldingQty(holding)}
                </td>
                <td className="whitespace-nowrap px-2 py-2.5 text-right tabular-nums text-[var(--ui-text)]">
                  {holding.invested == null ? goldDashboardCopy.dash : formatCompactRupees(holding.invested)}
                </td>
                <td
                  title={holding.value == null ? goldDashboardCopy.unavailable.price : undefined}
                  className="whitespace-nowrap px-2 py-2.5 text-right font-bold tabular-nums text-[var(--ui-text)]"
                >
                  {holding.value == null ? goldDashboardCopy.dash : formatCompactRupees(holding.value)}
                </td>
                <td className={`whitespace-nowrap px-2 py-2.5 text-right tabular-nums ${returnColor}`}>
                  {holding.return_pct == null ? goldDashboardCopy.dash : formatPercent(holding.return_pct)}
                </td>
                <td className="whitespace-nowrap px-2 py-2.5 text-right tabular-nums text-[var(--ui-text)]">
                  {holding.xirr == null ? (
                    <>
                      <span>{goldDashboardCopy.dash}</span>
                      {holding.xirr_hint === "needs_year" && (
                        <div className="text-[11px] font-normal text-[var(--ui-text-muted)]">
                          {goldDashboardCopy.xirrNeedsYear}
                        </div>
                      )}
                    </>
                  ) : (
                    formatPercent(holding.xirr)
                  )}
                </td>
                <td className="whitespace-nowrap px-2 py-2.5">
                  {holding.entry_precision === "rough" ? (
                    <StatusChip kind="rough" />
                  ) : holding.cost_basis_kind === "gift_or_inheritance" ? (
                    <StatusChip kind="gift" />
                  ) : isStale || holding.status === "stale" ? (
                    <span className="inline-flex items-center whitespace-nowrap rounded-full bg-[var(--warn-bg)] px-2.5 py-0.5 font-heading text-xs font-bold text-[var(--warn-text)]">
                      {goldDashboardCopy.stale.priceDelayed}
                    </span>
                  ) : holding.chip ? (
                    <span className="inline-flex items-center whitespace-nowrap rounded-full bg-[var(--ui-card)] px-2.5 py-0.5 font-heading text-xs font-bold text-[var(--ui-text-muted)]">
                      {holding.chip}
                    </span>
                  ) : null}
                </td>
              </tr>
            );
          })}

          {showFamilyTotal && (
            <tr className="border-t border-[var(--ui-border)] font-bold text-[var(--ui-text)]">
              <td className="whitespace-nowrap px-2 py-2.5">{goldDashboardCopy.familyTotal}</td>
              <td className="px-2 py-2.5" />
              <td className="whitespace-nowrap px-2 py-2.5 text-right tabular-nums">
                {tiles.gold_quantity == null
                  ? goldDashboardCopy.dash
                  : `${formatGrams(tiles.gold_quantity)} ${goldDashboardCopy.fine}`}
              </td>
              <td className="whitespace-nowrap px-2 py-2.5 text-right tabular-nums">
                {tiles.invested == null ? goldDashboardCopy.dash : formatCompactRupees(tiles.invested)}
              </td>
              <td className="whitespace-nowrap px-2 py-2.5 text-right tabular-nums">
                {tiles.total_value == null ? goldDashboardCopy.dash : formatCompactRupees(tiles.total_value)}
              </td>
              <td className="whitespace-nowrap px-2 py-2.5 text-right tabular-nums" />
              <td className="whitespace-nowrap px-2 py-2.5 text-right tabular-nums">
                {tiles.xirr == null ? goldDashboardCopy.dash : formatPercent(tiles.xirr)}
              </td>
              <td className="px-2 py-2.5" />
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
