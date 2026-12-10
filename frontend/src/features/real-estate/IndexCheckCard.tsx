import { formatCompactRupees, formatDate } from "../../lib/format";
import { SourceBadge } from "../assets-shared/SourceBadge";
import type { ValuationSource } from "../assets-shared/SourceBadge.props";
import { realEstateCopy } from "./realEstateCopy";
import type { IndexCheckCardProps } from "./PropertyValuationTab.props";
import { realEstateValuationCopy as copy } from "./realEstateValuationCopy";

export function IndexCheckCard({
  property,
  estimate,
  onKeep,
  onUse,
  onEnter,
  onRatePerSqFt,
}: IndexCheckCardProps) {
  const currentCompact = formatCompactRupees(property.current_value);
  const estimateCompact = formatCompactRupees(estimate.value);

  return (
    <div className="space-y-3">
      <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="font-heading text-base font-semibold text-[var(--ui-text)]">
            {property.name}
          </h3>
          <SourceBadge source={property.source_label as ValuationSource} />
        </div>

        <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-3">
            <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
              {copy.tab.currentValue}
            </div>
            <div className="mt-1 font-heading text-lg font-semibold text-[var(--ui-text)]">
              {currentCompact}
            </div>
            <div className="mt-1 flex flex-wrap items-center gap-1.5 font-body text-xs text-[var(--ui-text-muted)]">
              <SourceBadge source={property.source_label as ValuationSource} />
              <span aria-hidden="true">·</span>
              <span>{formatDate(property.as_of)}</span>
            </div>
          </div>

          <div className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-3">
            <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
              {copy.tab.indexEstimate}
            </div>
            <div className="mt-1 font-heading text-lg font-semibold text-[var(--ui-text)]">
              {estimateCompact}
            </div>
            <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
              {estimate.source_label}
            </div>
          </div>

          <div className="flex flex-col justify-between rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-3">
            <div className="font-body text-xs font-medium text-[var(--ui-text-muted)]">
              {copy.tab.netValue}
            </div>
            <div className="mt-1 font-heading text-lg font-semibold text-[var(--ui-text)]">
              {formatCompactRupees(property.net_value)}
            </div>
            <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
              {copy.tab.afterLoan.replace("{amount}", formatCompactRupees(property.loans))}
            </div>
          </div>
        </div>

        <div className="mt-3 rounded-[var(--radius-md)] border border-[var(--warn-border)] bg-[var(--warn-bg)] px-3 py-2.5 font-body text-xs text-[var(--warn-text)]">
          <strong className="font-semibold">
            {copy.check.stillAbout.replace("{amount}", currentCompact)}
          </strong>
        </div>

        <div className="mt-3 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={onKeep}
            className="inline-flex items-center justify-center rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 font-heading text-xs font-semibold text-[var(--ui-text)] hover:border-[var(--ui-border-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {copy.check.keep.replace("{amount}", currentCompact)}
          </button>
          <button
            type="button"
            onClick={() =>
              onUse({
                value: estimate.value,
                as_of: estimate.as_of,
                source: "index_estimate_accepted",
              })
            }
            className="inline-flex items-center justify-center rounded-[var(--radius-md)] bg-[var(--pos)] px-3 py-2 font-heading text-xs font-semibold text-[var(--ui-on-green)] shadow-[var(--shadow-sm)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {copy.check.use.replace("{amount}", estimateCompact)}
          </button>
          <button
            type="button"
            onClick={onEnter}
            className="inline-flex items-center justify-center rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 font-heading text-xs font-semibold text-[var(--ui-text)] hover:border-[var(--ui-border-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {copy.check.enter}
          </button>
          <button
            type="button"
            onClick={onRatePerSqFt}
            className="inline-flex items-center justify-center rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 font-heading text-xs font-semibold text-[var(--ui-text)] hover:border-[var(--ui-border-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {copy.check.ratePerSqFt}
          </button>
        </div>
      </section>

      <p className="font-body text-xs text-[var(--ui-text-muted)]">{realEstateCopy.disclaimer}</p>
    </div>
  );
}
