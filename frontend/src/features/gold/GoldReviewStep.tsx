import type { ReactNode } from "react";
import { Button } from "../../components/Button";
import {
  formatDate,
  formatGrams,
  formatPercent,
  formatRupees,
} from "../../lib/format";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import { goldCopy } from "./goldCopy";
import { goldAddCopy } from "./goldAddCopy";
import type { GoldHoldingResponse } from "./goldAdd.types";

export interface GoldReviewStepProps {
  data: GoldHoldingResponse;
  onSave: () => void;
  onBack: () => void;
  children?: ReactNode;
}

export function GoldReviewStep({
  data,
  onSave,
  onBack,
  children,
}: GoldReviewStepProps) {
  const { holding } = data;
  const ownerName = holding.owners[0]?.name;
  const titleText = ownerName ? `${holding.name} · ${ownerName}` : holding.name;

  return (
    <section className="space-y-[var(--space-4)]">
      <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
        <h6
          tabIndex={-1}
          className="mb-[var(--space-3)] font-[var(--font-display)] text-[length:var(--type-body-size)] font-bold text-[var(--ui-text)] focus:outline-none"
        >
          {titleText}
        </h6>

        <dl className="space-y-[var(--space-2)] text-[length:var(--type-caption-size)]">
          {data.gross_weight_g !== null && (
            <div className="flex items-center justify-between gap-[var(--space-3)] py-[var(--space-1)]">
              <dt className="text-[var(--ui-text-muted)]">{goldAddCopy.review.weight}</dt>
              <dd className="font-semibold tabular-nums text-[var(--ui-text)]">
                {formatGrams(data.gross_weight_g)}
                {data.purity_code ? ` · ${data.purity_code.toUpperCase()}` : ""}
              </dd>
            </div>
          )}

          <div className="flex items-center justify-between gap-[var(--space-3)] py-[var(--space-1)]">
            <dt className="text-[var(--ui-text-muted)]">{goldAddCopy.review.fine}</dt>
            <dd
              data-testid="gd-review-fine-grams"
              className="font-semibold tabular-nums text-[var(--ui-text)]"
            >
              {formatGrams(holding.fine_grams)}
            </dd>
          </div>

          <div className="flex items-start justify-between gap-[var(--space-3)] py-[var(--space-1)]">
            <dt className="text-[var(--ui-text-muted)]">{goldAddCopy.review.value}</dt>
            <dd className="text-right">
              <div
                data-testid="gd-review-value"
                className="font-semibold tabular-nums text-[var(--ui-text)]"
              >
                {formatRupees(holding.value)}
              </div>
              <div className="text-[var(--ui-text-muted)]">
                {`${goldCopy.rateTitle} · ${formatDate(holding.as_of)}`}
              </div>
            </dd>
          </div>

          <div className="flex items-center justify-between gap-[var(--space-3)] py-[var(--space-1)]">
            <dt className="text-[var(--ui-text-muted)]">{goldAddCopy.review.invested}</dt>
            <dd className="font-semibold tabular-nums text-[var(--ui-text)]">
              {formatRupees(holding.invested)}
            </dd>
          </div>

          <div className="flex items-center justify-between gap-[var(--space-3)] py-[var(--space-1)]">
            <dt className="text-[var(--ui-text-muted)]">{goldAddCopy.review.profit}</dt>
            <dd className="font-semibold tabular-nums text-[var(--pos-text)]">
              {`${formatRupees(holding.gain)} · ${formatPercent(holding.return_pct, { digits: 2 })}`}
            </dd>
          </div>

          <div className="flex items-center justify-between gap-[var(--space-3)] py-[var(--space-1)]">
            <dt className="text-[var(--ui-text-muted)]">{goldAddCopy.review.xirr}</dt>
            <dd className="font-semibold tabular-nums text-[var(--ui-text)]">
              {holding.xirr !== null
                ? formatPercent(holding.xirr, { digits: 2 })
                : goldAddCopy.dash}
            </dd>
          </div>
        </dl>
      </div>

      <div className="rounded-[var(--radius-md)] bg-[var(--ui-card)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
        {goldAddCopy.review.xirrNote}
      </div>

      {children}

      <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
        {goldCopy.disclaimer}
      </p>

      <div className="flex items-center justify-between pt-[var(--space-2)]">
        <Button type="button" variant="secondary" onClick={onBack}>
          {assetsSharedCopy.steps.back}
        </Button>
        <Button type="button" variant="primary" onClick={onSave}>
          {goldAddCopy.review.save}
        </Button>
      </div>
    </section>
  );
}
