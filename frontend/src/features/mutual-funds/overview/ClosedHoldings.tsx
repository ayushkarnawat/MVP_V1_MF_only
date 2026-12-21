import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { formatDate, formatRupees } from "../../../lib/format";
import { usePrintMode } from "../../../lib/printMode";
import { DEBT_HOLDINGS_COPY, formatSignedRupees, formatXirr } from "../mfCopy";
import type { RealizedFund } from "../types";

export interface ClosedHoldingsProps {
  funds: RealizedFund[];
  memberId?: string;
}

export function ClosedHoldings({ funds, memberId }: ClosedHoldingsProps) {
  const [open, setOpen] = useState(false);
  const printMode = usePrintMode();

  const closedFunds = funds.filter(
    f => Boolean(f.closed_reason) && (!memberId || f.household_member_id === memberId),
  );
  if (closedFunds.length === 0) return null;

  return (
    <section
      aria-label={DEBT_HOLDINGS_COPY.closedTitle}
      className="rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] px-5 py-3"
    >
      {printMode ? (
        <h3 className="text-[15px] font-semibold text-[var(--ui-text)]">
          {DEBT_HOLDINGS_COPY.closedTitle}{" "}
          <span className="text-xs font-normal text-[var(--ui-text-muted)]">{closedFunds.length}</span>
        </h3>
      ) : (
        <button
          type="button"
          aria-expanded={open}
          data-clickable=""
          data-effect="expand"
          onClick={() => setOpen(v => !v)}
          className="flex w-full items-center justify-between gap-2 text-left text-[15px] font-semibold text-[var(--ui-text)]"
        >
          <span className="inline-flex items-center gap-2">
            <span>{DEBT_HOLDINGS_COPY.closedTitle}</span>
            <span className="text-xs font-normal text-[var(--ui-text-muted)]">{closedFunds.length}</span>
          </span>
          {open ? (
            <ChevronDown className="h-4 w-4 text-[var(--ui-text-muted)]" aria-hidden="true" />
          ) : (
            <ChevronRight className="h-4 w-4 text-[var(--ui-text-muted)]" aria-hidden="true" />
          )}
        </button>
      )}

      {(printMode || open) && (
        <div className="mt-2 divide-y divide-[var(--ui-divider)] border-t border-[var(--ui-divider)]">
          {closedFunds.map(f => (
            <div
              key={`${f.scheme_id}:${f.household_member_id}:${f.plan_type}`}
              data-testid="debt-closed-row"
              className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs"
            >
              <span className="flex flex-wrap items-center gap-2">
                <span className="font-semibold text-[var(--ui-text)]">{f.scheme_name}</span>
                {f.maturity_date && (
                  <span className="text-[var(--ui-text-muted)]">
                    {DEBT_HOLDINGS_COPY.matured(formatDate(f.maturity_date))}
                  </span>
                )}
              </span>
              <span className="tabular-nums text-[var(--ui-text)]">
                {DEBT_HOLDINGS_COPY.closedPayout(
                  formatRupees(f.payout),
                  formatSignedRupees(f.gain ?? f.realized_gain),
                  formatXirr(f.xirr),
                )}
              </span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
