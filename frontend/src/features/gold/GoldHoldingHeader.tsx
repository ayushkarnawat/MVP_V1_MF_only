import { formatGrams } from "../../lib/format";
import { goldCopy } from "./goldCopy";
import { goldDashboardCopy } from "./goldDashboardCopy";
import { goldDetailCopy } from "./goldDetailCopy";
import type { GoldHoldingDetail } from "./types";

export interface GoldHoldingHeaderProps {
  data: GoldHoldingDetail;
  asOf: string;
}

export function GoldHoldingHeader({ data, asOf }: GoldHoldingHeaderProps) {
  const { holding, early_exit_date, pledged, gross_weight_g, purity_code } = data;
  const typeLabel =
    goldDashboardCopy.filters[holding.gold_type as keyof typeof goldDashboardCopy.filters] ??
    holding.gold_type;
  const showEarlyExit = early_exit_date !== null && asOf >= early_exit_date;
  const ownerNames = holding.owners.map((owner) => owner.name).join(", ");
  const subParts = [
    ownerNames,
    gross_weight_g != null ? formatGrams(gross_weight_g) : null,
    purity_code != null ? purity_code.toUpperCase() : null,
  ].filter(Boolean);

  return (
    <header className="flex flex-wrap items-start justify-between gap-4">
      <div className="space-y-1">
        <nav
          aria-label={goldCopy.title}
          className="flex items-center gap-1.5 text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
        >
          <span>{goldCopy.title}</span>
          <span aria-hidden="true">{goldDetailCopy.header.breadcrumbSep}</span>
          <span aria-current="page">{typeLabel}</span>
        </nav>
        <h1 className="font-heading text-[length:var(--type-h1-size)] font-bold leading-tight text-[var(--ui-text)]">
          {holding.name}
        </h1>
        <div
          data-testid="gd-detail-owner"
          className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
        >
          {subParts.join(" \u00B7 ")}
        </div>
      </div>

      {(showEarlyExit || pledged) && (
        <div className="flex flex-wrap items-center gap-2">
          {showEarlyExit && (
            <span className="inline-flex items-center whitespace-nowrap rounded-full border border-[var(--warn-border)] bg-[var(--warn-bg)] px-2.5 py-0.5 font-heading text-[length:var(--type-caption-size)] font-bold text-[var(--warn-text)]">
              {goldDetailCopy.header.earlyExit}
            </span>
          )}
          {pledged && (
            <span className="inline-flex items-center whitespace-nowrap rounded-full border border-[var(--ui-border)] bg-[var(--ui-card)] px-2.5 py-0.5 font-heading text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text-muted)]">
              {goldDetailCopy.header.pledged}
            </span>
          )}
        </div>
      )}
    </header>
  );
}
