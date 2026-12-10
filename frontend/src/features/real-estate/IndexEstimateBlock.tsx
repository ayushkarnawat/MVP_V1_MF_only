import { useId } from "react";
import { formatCompactRupees } from "../../lib/format";
import { StatusChip } from "../assets-shared/StatusChip";
import { realEstateCopy } from "./realEstateCopy";
import type { IndexEstimateBlockProps } from "./PropertyValuationTab.props";
import { realEstateValuationCopy as copy } from "./realEstateValuationCopy";

export function IndexEstimateBlock({
  estimate,
  previousEstimate,
  fixed,
  onFixedChange,
}: IndexEstimateBlockProps) {
  const switchLabelId = useId();

  return (
    <div className="space-y-3">
      <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="font-heading text-base font-semibold text-[var(--ui-text)]">
            {copy.block.title}
          </h3>
          <StatusChip kind="estimated" />
        </div>
        <div className="mt-2 font-heading text-2xl font-bold text-[var(--ui-text)]">
          {formatCompactRupees(estimate.value)}
        </div>
        <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
          {estimate.source_label}
        </div>
      </section>

      {estimate.revised && previousEstimate !== null && (
        <div
          role="status"
          className="rounded-[var(--radius-md)] border border-[var(--info-border)] bg-[var(--info-bg)] px-3 py-2.5 font-body text-xs text-[var(--info-text)]"
        >
          <strong className="font-semibold">{realEstateCopy.todoCopy.indexRevised}</strong>{" "}
          <span data-testid="re-index-revision">
            {copy.block.revisionTail
              .replace("{from}", formatCompactRupees(previousEstimate.value))
              .replace("{to}", formatCompactRupees(estimate.value))}
          </span>
        </div>
      )}

      {estimate.lower_confidence && (
        <div
          role="status"
          className="rounded-[var(--radius-md)] border border-[var(--warn-border)] bg-[var(--warn-bg)] px-3 py-2.5 font-body text-xs text-[var(--warn-text)]"
        >
          <span>{copy.block.lowerLead} </span>
          <StatusChip kind="lower_confidence" />
          <span>{copy.block.lowerTail}</span>
        </div>
      )}

      <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4 shadow-[var(--shadow-sm)]">
        <div className="flex items-center justify-between gap-3">
          <span
            id={switchLabelId}
            className="font-body text-sm font-medium text-[var(--ui-text)]"
          >
            {realEstateCopy.todoCopy.keepFixed}
          </span>
          <button
            type="button"
            role="switch"
            aria-checked={fixed}
            aria-labelledby={switchLabelId}
            onClick={() => onFixedChange(!fixed)}
            className="inline-flex items-center gap-1 rounded-full border border-[var(--ui-border)] bg-[var(--ui-card)] p-0.5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            <span
              className={
                "rounded-full px-2.5 py-0.5 font-body text-xs font-medium " +
                (fixed
                  ? "bg-[var(--pos)] text-[var(--ui-on-green)]"
                  : "text-[var(--ui-text-muted)]")
              }
            >
              {copy.block.on}
            </span>
            <span
              className={
                "rounded-full px-2.5 py-0.5 font-body text-xs font-medium " +
                (!fixed
                  ? "bg-[var(--ui-elevated)] text-[var(--ui-text)] shadow-[var(--shadow-sm)]"
                  : "text-[var(--ui-text-muted)]")
              }
            >
              {copy.block.off}
            </span>
          </button>
        </div>
        <div className="mt-1 font-body text-xs text-[var(--ui-text-muted)]">
          {realEstateCopy.todoCopy.fixedExplanation}
        </div>
      </section>
    </div>
  );
}
