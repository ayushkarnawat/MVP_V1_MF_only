import { useId } from "react";
import { formatDate, formatGrams, formatPercent, formatRupees } from "../../lib/format";
import { PriceSourceLine } from "../assets-shared/PriceSourceLine";
import { goldDashboardCopy } from "./goldDashboardCopy";
import { goldDetailCopy } from "./goldDetailCopy";
import type { GoldHoldingDetail, GoldPriceView } from "./types";

export interface PhysicalDetailProps {
  data: GoldHoldingDetail;
  price: GoldPriceView;
  onTogglePledge: (next: boolean) => void;
  onAddJewellerQuote: () => void;
  onOverridePrice: () => void;
  lender?: string;
  outstanding?: string;
}

export function PhysicalDetail({
  data,
  price,
  onTogglePledge,
  onAddJewellerQuote,
  onOverridePrice,
  lender,
  outstanding,
}: PhysicalDetailProps) {
  const lenderLabelId = useId();
  const { holding, honest_number, pledged } = data;
  const isStale = price.stale_business_days > 3;
  const gainTone =
    holding.gain == null
      ? "text-[var(--ui-text)]"
      : holding.gain.trim().startsWith("-")
        ? "text-[var(--neg-text)]"
        : "text-[var(--pos-text)]";

  return (
    <div className="space-y-4">
      {isStale && (
        <div
          role="status"
          data-testid="gd-stale-banner"
          className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--warn-border)] bg-[var(--warn-bg)] px-4 py-3 text-[length:var(--type-caption-size)] text-[var(--warn-text)]"
        >
          <span>
            {goldDetailCopy.stale.banner
              .replace("{n}", String(price.stale_business_days))
              .replace("{date}", formatDate(price.as_of))}
          </span>
          <button
            type="button"
            onClick={onOverridePrice}
            className="font-semibold underline underline-offset-4 hover:opacity-80 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {goldDetailCopy.stale.override}
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-[var(--radius-md)] border border-[var(--warn-border)] bg-[var(--warn-bg)] p-4 text-[var(--ui-text)] space-y-1">
          <div className="text-[length:var(--type-caption-size)] font-medium text-[var(--warn-text)]">
            {goldDetailCopy.physical.valueToday}
          </div>
          <div
            data-testid="gd-physical-honest-number"
            className="font-heading text-[length:var(--type-data-large-size)] font-bold tabular-nums"
          >
            {honest_number == null ? goldDashboardCopy.dash : formatRupees(honest_number)}
          </div>
          <div
            data-testid="gd-physical-calculation"
            className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)] tabular-nums"
          >
            {holding.fine_grams == null
              ? goldDashboardCopy.dash
              : `${formatGrams(holding.fine_grams)} \u00D7 ${formatRupees(price.price_per_g)}`}
          </div>
        </div>

        <div className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] p-4 space-y-1">
          <div className="text-[length:var(--type-caption-size)] font-medium text-[var(--ui-text-muted)]">
            {goldDetailCopy.physical.invested}
          </div>
          <div className="font-heading text-[length:var(--type-data-large-size)] font-bold tabular-nums text-[var(--ui-text)]">
            {holding.invested == null ? goldDashboardCopy.dash : formatRupees(holding.invested)}
          </div>
          <div className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
            {goldDetailCopy.physical.investedSub}
          </div>
        </div>

        <div className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] p-4 space-y-1">
          <div className="text-[length:var(--type-caption-size)] font-medium text-[var(--ui-text-muted)]">
            {goldDetailCopy.physical.profitLoss}
          </div>
          <div
            className={`font-heading text-[length:var(--type-data-large-size)] font-bold tabular-nums ${gainTone}`}
          >
            {holding.gain == null ? goldDashboardCopy.dash : formatRupees(holding.gain)}
          </div>
          {holding.return_pct != null && (
            <div className="text-[length:var(--type-caption-size)] tabular-nums text-[var(--ui-text-muted)]">
              {formatPercent(holding.return_pct, { digits: 2 })}
            </div>
          )}
        </div>

        <div className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] p-4 space-y-1">
          <div className="text-[length:var(--type-caption-size)] font-medium text-[var(--ui-text-muted)]">
            {goldDetailCopy.physical.xirr}
          </div>
          <div className="font-heading text-[length:var(--type-data-large-size)] font-bold tabular-nums text-[var(--ui-text)]">
            {holding.xirr == null ? goldDashboardCopy.dash : formatPercent(holding.xirr, { digits: 2 })}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 space-y-3 lg:col-span-2">
          <h2 className="font-heading text-[length:var(--type-h2-size)] font-semibold text-[var(--ui-text)]">
            {goldDetailCopy.physical.whyHeading}
          </h2>
          <p className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] p-3 text-[length:var(--type-caption-size)] text-[var(--ui-text)]">
            {goldDetailCopy.physical.whyBody}
          </p>
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--ui-divider)] pb-2 text-[length:var(--type-caption-size)]">
            <span className="text-[var(--ui-text-muted)]">
              {goldDetailCopy.physical.priceSource}
            </span>
            <PriceSourceLine quote={price} />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 text-[length:var(--type-caption-size)]">
            <span className="text-[var(--ui-text-muted)]">
              {goldDetailCopy.physical.resaleDeduction}
            </span>
            <span className="flex items-center gap-1.5 text-[var(--ui-text)]">
              <span>{goldDetailCopy.physical.noneApplied}</span>
              <span aria-hidden="true" className="text-[var(--ui-text-muted)]">{"\u00B7"}</span>
              <button
                type="button"
                onClick={onAddJewellerQuote}
                className="font-medium text-[var(--ui-text)] underline underline-offset-4 hover:text-[var(--pos-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              >
                {goldDetailCopy.physical.addQuote}
              </button>
            </span>
          </div>
        </section>

        <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 space-y-3">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-heading text-[length:var(--type-h2-size)] font-semibold text-[var(--ui-text)]">
              {goldDetailCopy.physical.pledgeHeading}
            </h2>
            <button
              type="button"
              role="switch"
              aria-checked={pledged}
              aria-label={goldDetailCopy.header.pledged}
              onClick={() => onTogglePledge(!pledged)}
              className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none ${
                pledged
                  ? "border-transparent bg-[var(--pos)]"
                  : "border-[var(--ui-border)] bg-[var(--ui-card)]"
              }`}
            >
              <span
                aria-hidden="true"
                className={`inline-block h-4 w-4 rounded-full bg-[var(--ui-elevated)] transition-transform motion-reduce:transition-none ${
                  pledged ? "translate-x-6" : "translate-x-1"
                }`}
              />
            </button>
          </div>

          {pledged && (
            <div className="space-y-3">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <label
                    id={lenderLabelId}
                    className="block text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
                  >
                    {goldDetailCopy.physical.lender}
                  </label>
                  <input
                    type="text"
                    readOnly
                    aria-labelledby={lenderLabelId}
                    value={lender ?? ""}
                    className="w-full rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                  />
                </div>
                <div className="space-y-1">
                  <div className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                    {goldDetailCopy.physical.outstanding}
                  </div>
                  <div
                    data-testid="gd-physical-outstanding"
                    className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 text-[length:var(--type-body-size)] font-medium tabular-nums text-[var(--ui-text)]"
                  >
                    {outstanding == null ? "" : formatRupees(outstanding)}
                  </div>
                </div>
              </div>
              <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
                {goldDetailCopy.physical.pledgeNote}
              </p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
