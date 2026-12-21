import { useEffect, useId, useRef } from "react";
import { Info, X } from "lucide-react";
import { diffDecimalStrings, formatDecimal } from "../../../lib/decimal";
import { formatDate, formatPercent, formatRupees } from "../../../lib/format";
import { DEBT_HOLDINGS_COPY, formatUnits } from "../mfCopy";
import type { SegregationBlock } from "../types";

export interface SidePocketDrawerProps {
  open: boolean;
  onClose: () => void;
  schemeName: string;
  segregation: SegregationBlock | null;
}

function formatExactRupees(value: string | null | undefined): string {
  if (value == null) return "—";
  return `₹${formatUnits(formatDecimal(value))}`;
}

export function SidePocketDrawer({ open, onClose, schemeName, segregation }: SidePocketDrawerProps) {
  const titleId = useId();
  const drawerRef = useRef<HTMLDivElement>(null);
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  });

  useEffect(() => {
    if (!open || !segregation) return;
    const previousFocus = document.activeElement as HTMLElement | null;
    const focusable = () =>
      Array.from(
        drawerRef.current?.querySelectorAll<HTMLElement>(
          'button:not([disabled]), [href], input:not([disabled]), select, textarea, [tabindex="0"]',
        ) ?? [],
      );
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onCloseRef.current();
      } else if (e.key === "Tab") {
        const targets = focusable();
        const first = targets[0];
        const last = targets[targets.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last?.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first?.focus();
        }
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    focusable()[0]?.focus();
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      if (previousFocus?.isConnected) {
        previousFocus.focus();
      }
    };
  }, [open, segregation]);

  if (!open || !segregation) return null;

  const formattedDate = formatDate(segregation.date);
  const hasShare = segregation.main_share_pct != null;
  const mainShare = hasShare
    ? formatPercent(segregation.main_share_pct, { digits: 0 }).replace("%", "")
    : null;
  const pocketShare = hasShare
    ? formatPercent(diffDecimalStrings("100", segregation.main_share_pct!), { digits: 0 }).replace("%", "")
    : null;

  const rows: Array<{ label: string; value: string }> = [
    { label: DEBT_HOLDINGS_COPY.originalCost, value: formatRupees(segregation.original_cost) },
    { label: DEBT_HOLDINGS_COPY.mainNav(formattedDate), value: formatExactRupees(segregation.main_nav) },
    { label: DEBT_HOLDINGS_COPY.pocketNav(formattedDate), value: formatExactRupees(segregation.pocket_nav) },
    {
      label: mainShare != null
        ? DEBT_HOLDINGS_COPY.mainCost(mainShare)
        : DEBT_HOLDINGS_COPY.mainCost("").replace(" (%)", ""),
      value: formatExactRupees(segregation.main_cost),
    },
    {
      label: pocketShare != null
        ? DEBT_HOLDINGS_COPY.pocketCost(pocketShare)
        : DEBT_HOLDINGS_COPY.pocketCost("").replace(" (%)", ""),
      value: formatExactRupees(segregation.pocket_cost),
    },
  ];

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/45 motion-reduce:transition-none"
      onClick={onClose}
    >
      <div
        ref={drawerRef}
        data-testid="debt-pocket-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        onClick={e => e.stopPropagation()}
        className="flex h-full w-full max-w-[480px] flex-col gap-4 overflow-y-auto border-l border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id={titleId} className="text-lg font-semibold text-[var(--ui-text)]">
              {DEBT_HOLDINGS_COPY.drawerTitle}
            </h2>
            <p className="mt-1 text-xs text-[var(--ui-text-muted)]">
              {DEBT_HOLDINGS_COPY.drawerSubtitle(schemeName, formattedDate)}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={DEBT_HOLDINGS_COPY.close}
            data-clickable=""
            data-effect="close"
            className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-[var(--ui-text-muted)] hover:bg-[var(--ui-row-hover)] hover:text-[var(--ui-text)]"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <p className="text-xs leading-relaxed text-[var(--ui-text-muted)]">
          {DEBT_HOLDINGS_COPY.splitExplanation}
        </p>

        <table className="w-full border-collapse text-sm">
          <tbody className="divide-y divide-[var(--ui-divider)]">
            {rows.map(item => (
              <tr key={item.label} data-testid="debt-pocket-row">
                <td className="py-2.5 pr-4 text-[var(--ui-text)]">{item.label}</td>
                <td className="py-2.5 text-right font-semibold tabular-nums text-[var(--ui-text)]">
                  {item.value}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <p className="text-xs leading-relaxed text-[var(--ui-text-muted)]">
          {DEBT_HOLDINGS_COPY.holdingPeriod}
        </p>

        <div className="flex items-start gap-2.5 rounded-xl border border-[var(--info-border)] bg-[var(--info-bg)] px-3.5 py-3 text-xs text-[var(--ui-text)]">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[var(--info-text)]" aria-hidden="true" />
          <span>{DEBT_HOLDINGS_COPY.method}</span>
        </div>
      </div>
    </div>
  );
}
