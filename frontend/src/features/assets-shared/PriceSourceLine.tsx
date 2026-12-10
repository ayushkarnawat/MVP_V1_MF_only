import { useState } from "react";
import { Modal } from "../../components/Modal";
import { formatDataDate } from "../../lib/dataDates";
import { formatPercent, formatRupees } from "../../lib/format";
import { goldCopy } from "../gold/goldCopy";
import { assetsSharedCopy } from "./assetsSharedCopy";
import { StatusChip } from "./StatusChip";
import type { PriceSourceLineProps } from "./PriceSourceLine.props";

export function PriceSourceLine({ quote }: PriceSourceLineProps) {
  const [open, setOpen] = useState(false);
  return <>
    <button type="button" data-testid="gx-price-source-line" aria-haspopup="dialog" aria-expanded={open} onClick={() => setOpen(true)} className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)] underline decoration-dotted underline-offset-4 hover:text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]">
      {[formatDataDate("goldRate", quote.as_of), goldCopy.rateSource].filter(Boolean).join(" · ")}
    </button>
    <Modal isOpen={open} onClose={() => setOpen(false)} title={goldCopy.rateTitle} variant="sheet">
      <div data-testid="gx-price-source-sheet" className="space-y-3 text-[var(--ui-text)]">
        <p className="font-heading text-2xl font-bold tabular-nums">{formatRupees(quote.price_per_g)} {goldCopy.perGram}</p>
        <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">{formatDataDate("goldRate", quote.as_of)} · <StatusChip kind="indicative" /></p>
        {quote.inputs_count !== undefined && <p className="rounded-md bg-[var(--ui-card)] p-3 text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">{goldCopy.rateMethod.replace("{count}", String(quote.inputs_count))}</p>}
        <dl className="space-y-2 text-[length:var(--type-caption-size)]">
          {quote.inputs_count !== undefined && <div className="flex justify-between gap-3"><dt>{goldCopy.etfsUsed}</dt><dd className="font-bold tabular-nums">{quote.inputs_count}</dd></div>}
          {quote.spread_pct !== undefined && <div className="flex justify-between gap-3"><dt>{goldCopy.spread}</dt><dd className="font-bold tabular-nums">{formatPercent(quote.spread_pct, { digits: 2 })}</dd></div>}
          {quote.last_check && <div className="flex justify-between gap-3"><dt>{goldCopy.lastCheck} ({quote.last_check.label})</dt><dd className="font-bold tabular-nums">{goldCopy.within} {formatPercent(quote.last_check.within_pct)}</dd></div>}
          {quote.price_22k_per_g !== undefined && <div className="flex justify-between gap-3"><dt>{goldCopy.purity22k}</dt><dd className="tabular-nums">{formatRupees(quote.price_22k_per_g)} {goldCopy.perGram}</dd></div>}
        </dl>
        <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">{goldCopy.rateExplanation}</p>
        <div className="flex justify-end"><button type="button" onClick={() => setOpen(false)} className="rounded-md bg-[var(--ui-card)] px-3 py-2 font-semibold hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]">{assetsSharedCopy.close}</button></div>
      </div>
    </Modal>
  </>;
}
