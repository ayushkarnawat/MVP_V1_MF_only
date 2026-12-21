import { Modal } from "../../components/Modal";
import { formatDataDate } from "../../lib/dataDates";
import { formatPercent, formatRupees } from "../../lib/format";
import { assetsSharedCopy } from "../assets-shared/assetsSharedCopy";
import type { PriceSourceQuote } from "../assets-shared/PriceSourceLine.props";
import { StatusChip } from "../assets-shared/StatusChip";
import { goldCopy } from "./goldCopy";

export interface PriceSourceSheetProps {
  quote: PriceSourceQuote;
  open: boolean;
  onClose: () => void;
}

export function PriceSourceSheet({ quote, open, onClose }: PriceSourceSheetProps) {
  return (
    <Modal isOpen={open} onClose={onClose} title={goldCopy.rateTitle} variant="sheet">
      <div className="space-y-[var(--space-3)] text-[var(--ui-text)]">
        <p className="font-[family-name:var(--font-display)] text-[length:var(--type-h1-size)] font-bold tabular-nums text-[var(--ui-text)]">
          {formatRupees(quote.price_per_g)} {goldCopy.perGram}
        </p>
        <div className="flex items-center gap-[var(--space-2)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          <span>{formatDataDate("goldRate", quote.as_of)}</span>
          <span aria-hidden="true">·</span>
          <StatusChip kind="indicative" />
        </div>
        {quote.inputs_count !== undefined && (
          <div className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-card)] p-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--ui-text)]">
            {goldCopy.rateMethod.replace("{count}", String(quote.inputs_count))}
          </div>
        )}
        <table className="mt-[var(--space-2)] w-full text-[length:var(--type-caption-size)]">
          <tbody>
            {quote.inputs_count !== undefined && (
              <tr className="border-b border-[var(--ui-divider)]">
                <td className="py-[var(--space-2)] text-[var(--ui-text)]">{goldCopy.etfsUsed}</td>
                <td data-testid="gd-source-inputs" className="py-[var(--space-2)] text-right font-bold tabular-nums text-[var(--ui-text)]">
                  {quote.inputs_count}
                </td>
              </tr>
            )}
            {quote.spread_pct !== undefined && (
              <tr className="border-b border-[var(--ui-divider)]">
                <td className="py-[var(--space-2)] text-[var(--ui-text)]">{goldCopy.spread}</td>
                <td data-testid="gd-source-spread" className="py-[var(--space-2)] text-right font-bold tabular-nums text-[var(--ui-text)]">
                  {formatPercent(quote.spread_pct, { digits: 2 })}
                </td>
              </tr>
            )}
            {quote.last_check && (
              <tr className="border-b border-[var(--ui-divider)]">
                <td className="py-[var(--space-2)] text-[var(--ui-text)]">
                  {goldCopy.lastCheck} ({quote.last_check.label})
                </td>
                <td data-testid="gd-source-last-check" className="py-[var(--space-2)] text-right font-bold tabular-nums text-[var(--ui-text)]">
                  {goldCopy.within} {formatPercent(quote.last_check.within_pct)}
                </td>
              </tr>
            )}
            {quote.price_22k_per_g !== undefined && (
              <tr>
                <td className="py-[var(--space-2)] text-[var(--ui-text)]">{goldCopy.purity22k}</td>
                <td data-testid="gd-source-22k" className="py-[var(--space-2)] text-right tabular-nums text-[var(--ui-text)]">
                  {formatRupees(quote.price_22k_per_g)} {goldCopy.perGram}
                </td>
              </tr>
            )}
          </tbody>
        </table>
        <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldCopy.rateExplanation}
        </p>
        <div className="flex justify-end pt-[var(--space-1)]">
          <button
            type="button"
            onClick={onClose}
            className="rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[length:var(--type-caption-size)] font-bold text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {assetsSharedCopy.close}
          </button>
        </div>
      </div>
    </Modal>
  );
}
