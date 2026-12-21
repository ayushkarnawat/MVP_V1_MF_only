import { TriangleAlert } from "lucide-react";
import { formatDate } from "../../../lib/format";
import { DEBT_HOLDINGS_COPY } from "../mfCopy";
import type { NotCountedFund } from "../types";

export interface NotCountedBannerProps {
  funds: readonly NotCountedFund[] | null | undefined;
  onWhy: () => void;
}

function detailLine(fund: NotCountedFund): string {
  const reasonText =
    DEBT_HOLDINGS_COPY.notCountedReasons[fund.reason] ??
    DEBT_HOLDINGS_COPY.notCountedReasons.no_price;
  return DEBT_HOLDINGS_COPY.notCountedDetail(
    fund.name,
    reasonText,
    formatDate(fund.last_nav_date)
  );
}

export function NotCountedBanner({ funds, onWhy }: NotCountedBannerProps) {
  if (!funds || funds.length === 0) {
    return null;
  }

  const whyButton = (
    <button
      type="button"
      data-clickable=""
      data-effect="open"
      onClick={onWhy}
      className="inline font-semibold text-[var(--warn-text)] underline underline-offset-2 hover:opacity-80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ui-focus)] rounded"
    >
      {DEBT_HOLDINGS_COPY.why}
    </button>
  );

  return (
    <div
      role="status"
      data-testid="debt-not-counted-banner"
      className="flex items-start gap-[10px] rounded-[12px] border border-[var(--warn-border)] bg-[var(--warn-bg)] px-[14px] py-[12px] text-[13px] leading-[1.45] text-[var(--ui-text)]"
    >
      <TriangleAlert
        size={16}
        aria-hidden="true"
        className="mt-0.5 shrink-0 text-[var(--warn-text)]"
      />
      <div className="min-w-0 flex-1">
        {funds.length === 1 ? (
          <>
            <strong className="font-semibold">
              {DEBT_HOLDINGS_COPY.notCounted(funds.length)}
            </strong>{" "}
            <span>{detailLine(funds[0])}</span>{" "}
            {whyButton}
          </>
        ) : (
          <>
            <div className="flex flex-wrap items-baseline gap-x-2">
              <strong className="font-semibold">
                {DEBT_HOLDINGS_COPY.notCounted(funds.length)}
              </strong>
              {whyButton}
            </div>
            <ul className="mt-1 space-y-0.5">
              {funds.map(fund => (
                <li key={fund.scheme_id}>{detailLine(fund)}</li>
              ))}
            </ul>
          </>
        )}
      </div>
    </div>
  );
}
