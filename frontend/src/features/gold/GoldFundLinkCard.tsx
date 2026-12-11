import { formatCompactRupees, formatIndianInteger, formatPercent } from "../../lib/format";
import { goldCopy } from "./goldCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";
import { goldDetailCopy } from "./goldDetailCopy";
import type { GoldHoldingDetail } from "./types";

export interface GoldFundLinkCardProps {
  data: GoldHoldingDetail;
  onOpenFund: (id: string) => void;
}

function formatUnits(value: string): string {
  const trimmed = value.trim();
  const intStr = trimmed.split(".")[0] || "0";
  const sign = intStr.startsWith("-") ? "-" : "";
  const digits = sign ? intStr.slice(1) : intStr;
  return `${sign}${formatIndianInteger(BigInt(digits || "0"))} ${goldDashboardCopy.units}`;
}

export function GoldFundLinkCard({ data, onOpenFund }: GoldFundLinkCardProps) {
  const { holding } = data;
  const ownerNames = holding.owners.map((owner) => owner.name).join(", ");
  const returnColor =
    holding.return_pct == null
      ? "text-[var(--ui-text)]"
      : holding.return_pct.trim().startsWith("-")
        ? "text-[var(--neg-text)]"
        : "text-[var(--pos-text)]";

  return (
    <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 space-y-3">
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-[length:var(--type-caption-size)]">
          <thead>
            <tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
              {goldCopy.columns.map((col, idx) => (
                <th
                  key={col}
                  scope="col"
                  className={`px-2.5 py-2 font-bold uppercase tracking-wider ${idx >= 2 ? "text-right" : ""}`}
                >
                  {col}
                </th>
              ))}
              <th scope="col" className="px-2.5 py-2" />
            </tr>
          </thead>
          <tbody>
            <tr className="border-b border-[var(--ui-divider)] last:border-b-0">
              <td className="px-2.5 py-3">
                <div className="font-bold text-[var(--ui-text)]">{holding.name}</div>
                <div className="text-[var(--ui-text-muted)]">{goldDashboardCopy.filters.fund}</div>
              </td>
              <td className="px-2.5 py-3 text-[var(--ui-text-muted)]">{ownerNames}</td>
              <td className="px-2.5 py-3 text-right whitespace-nowrap tabular-nums text-[var(--ui-text)]">
                {formatUnits(holding.quantity)}
              </td>
              <td className="px-2.5 py-3 text-right whitespace-nowrap tabular-nums text-[var(--ui-text)]">
                {holding.invested == null
                  ? goldDashboardCopy.dash
                  : formatCompactRupees(holding.invested)}
              </td>
              <td className="px-2.5 py-3 text-right whitespace-nowrap font-bold tabular-nums text-[var(--ui-text)]">
                {holding.value == null ? goldDashboardCopy.dash : formatCompactRupees(holding.value)}
              </td>
              <td className={`px-2.5 py-3 text-right whitespace-nowrap tabular-nums ${returnColor}`}>
                {holding.return_pct == null
                  ? goldDashboardCopy.dash
                  : formatPercent(holding.return_pct)}
              </td>
              <td className="px-2.5 py-3 text-right whitespace-nowrap tabular-nums text-[var(--ui-text)]">
                {holding.xirr == null ? goldDashboardCopy.dash : formatPercent(holding.xirr)}
              </td>
              <td className="px-2.5 py-3">
                <span className="inline-flex items-center whitespace-nowrap rounded-full bg-[var(--ui-card)] px-2.5 py-0.5 font-heading text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text-muted)]">
                  {goldDetailCopy.fund.tag}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div
        role="note"
        className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--info-border)] bg-[var(--info-bg)] px-4 py-3 text-[length:var(--type-caption-size)] text-[var(--ui-text)] sm:flex-nowrap"
      >
        <p>{`${holding.name} ${goldDetailCopy.fund.body}`}</p>
        <button
          type="button"
          onClick={() => onOpenFund(holding.id)}
          className="shrink-0 font-bold text-[var(--ui-text)] hover:underline hover:underline-offset-4 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
        >
          {goldDetailCopy.fund.view}
        </button>
      </div>
    </section>
  );
}
