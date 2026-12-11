import { AlertTriangle } from "lucide-react";
import { Button } from "../../components/Button";
import { formatCompactRupees, formatPercent, formatRupees } from "../../lib/format";
import { istToday } from "../../lib/homeToday";
import { realEstateLoanRentCopy } from "./realEstateLoanRentCopy";
import type { Loan } from "./loanRent.props";

const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function parseIsoYearMonth(iso: string): { year: number; month: number } | null {
  const m = iso.trim().match(/^(\d{4})-(\d{2})-\d{2}/);
  if (!m) return null;
  const year = Number(m[1]);
  const month = Number(m[2]);
  if (month < 1 || month > 12) return null;
  return { year, month };
}

function formatMonthYear(year: number, month: number): string {
  return `${MONTH_NAMES[month - 1]} ${year}`;
}

export function loanScheduleSummary(firstEmiDate: string, months: number, asOn: string) {
  if (months <= 0) return null;
  const start = parseIsoYearMonth(firstEmiDate);
  const current = parseIsoYearMonth(asOn);
  if (!start || !current) return null;

  const rawPaid = (current.year - start.year) * 12 + (current.month - start.month) + 1;
  const emisPaid = Math.max(0, Math.min(months, rawPaid));
  const endTotalMonths = start.year * 12 + (start.month - 1) + (months - 1);
  const endYear = Math.floor(endTotalMonths / 12);
  const endMonth = (endTotalMonths % 12) + 1;
  const remaining = Math.max(0, months - emisPaid);
  const remYears = Math.floor(remaining / 12);
  const remMonths = remaining % 12;
  const remParts = [
    ...(remYears > 0 ? [`${remYears} yrs`] : []),
    ...(remMonths > 0 ? [`${remMonths} m`] : []),
  ];

  return {
    emisPaid,
    startLabel: formatMonthYear(start.year, start.month),
    asOnLabel: formatMonthYear(current.year, current.month),
    endLabel: formatMonthYear(endYear, endMonth),
    remainingLabel: remParts.length > 0 ? `${remParts.join(" ")} ${realEstateLoanRentCopy.loan.left}` : "",
  };
}

function monthsBetweenDates(fromIso: string, toIso: string): number {
  const from = parseIsoYearMonth(fromIso);
  const to = parseIsoYearMonth(toIso);
  if (!from || !to) return 0;
  return Math.max(0, (to.year - from.year) * 12 + (to.month - from.month));
}

export interface LoanPanelProps {
  loans: Loan[];
  propertyValue: string;
  netValue: string;
  onAddLoan: () => void;
  onUseEstimate: (loan: Loan) => void;
}

export function LoanPanel({
  loans,
  propertyValue,
  netValue,
  onAddLoan,
  onUseEstimate,
}: LoanPanelProps) {
  void propertyValue;
  const copy = realEstateLoanRentCopy.loan;

  return (
    <div className="flex flex-col gap-[var(--space-4)] font-body text-[var(--ui-text)]">
      <div className="flex justify-end">
        <Button type="button" variant="secondary" size="sm" onClick={onAddLoan}>
          {copy.add}
        </Button>
      </div>

      {loans.map((loan, index) => {
        const isEstimate = loan.source === "estimate";
        const compactOutstanding = formatCompactRupees(loan.outstanding);
        const rateText = formatPercent(loan.rate);
        const tenureText =
          loan.months % 12 === 0
            ? `${rateText} · ${loan.months / 12} ${copy.years}`
            : rateText;
        const schedule = loanScheduleSummary(loan.first_emi_date, loan.months, loan.as_on);
        const monthsAgo = monthsBetweenDates(loan.as_on, istToday());
        const lastUpdatedText =
          monthsAgo === 1
            ? copy.lastUpdatedOne
            : monthsAgo > 1
              ? copy.lastUpdated.replace("{n}", String(monthsAgo))
              : null;

        return (
          <div key={`${loan.first_emi_date}-${index}`} className="flex flex-col gap-[var(--space-3)]">
            {isEstimate && (
              <div className="flex flex-wrap items-center justify-between gap-[var(--space-3)] rounded-[var(--radius-md)] border border-[var(--warn-border)] bg-[var(--warn-bg)] px-[var(--space-4)] py-[var(--space-3)] text-sm text-[var(--warn-text)]">
                <div className="flex items-center gap-[var(--space-2)]">
                  <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>
                    {lastUpdatedText ? `${lastUpdatedText} ` : ""}
                    {copy.estimatedNow} <b>{compactOutstanding}</b>.
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => onUseEstimate(loan)}
                  className="cursor-pointer rounded-[var(--radius-sm)] font-bold underline underline-offset-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
                >
                  {copy.useEstimated.replace("{amount}", compactOutstanding)}
                </button>
              </div>
            )}

            <div className="grid grid-cols-1 gap-[var(--space-4)] md:grid-cols-2">
              <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
                <div className="mb-[var(--space-3)] flex flex-wrap items-center gap-[var(--space-2)]">
                  <h6 className="font-display text-sm font-semibold text-[var(--ui-text)]">
                    {copy.title}
                  </h6>
                  <span className="inline-flex items-center rounded-full border border-[var(--ui-border)] px-2.5 py-0.5 text-xs font-semibold text-[var(--ui-text-muted)]">
                    {loan.source_label}
                  </span>
                </div>

                <dl className="flex flex-col gap-[var(--space-2)] text-xs">
                  <div className="flex items-center justify-between gap-[var(--space-2)]">
                    <dt className="text-[var(--ui-text-muted)]">{copy.original}</dt>
                    <dd className="font-semibold text-[var(--ui-text)]">
                      {formatRupees(loan.amount)}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between gap-[var(--space-2)]">
                    <dt className="text-[var(--ui-text-muted)]">{copy.rateTenure}</dt>
                    <dd className="font-semibold text-[var(--ui-text)]">{tenureText}</dd>
                  </div>
                  <div className="flex items-center justify-between gap-[var(--space-2)]">
                    <dt className="text-[var(--ui-text-muted)]">{copy.emi}</dt>
                    <dd className="font-semibold text-[var(--ui-text)]">
                      {formatRupees(loan.emi)} {copy.emiCheck}
                    </dd>
                  </div>
                  {schedule && (
                    <div className="flex items-center justify-between gap-[var(--space-2)]">
                      <dt className="text-[var(--ui-text-muted)]">{copy.emisPaid}</dt>
                      <dd className="font-semibold text-[var(--ui-text)]">
                        {schedule.emisPaid} ({schedule.startLabel} → {schedule.asOnLabel})
                      </dd>
                    </div>
                  )}
                  <div className="flex items-center justify-between gap-[var(--space-2)]">
                    <dt className="text-[var(--ui-text-muted)]">{copy.outstanding}</dt>
                    <dd
                      data-testid="re-loan-outstanding"
                      className="font-semibold text-[var(--ui-text)]"
                    >
                      {formatRupees(loan.outstanding)}
                    </dd>
                  </div>
                  {schedule && (
                    <div className="flex items-center justify-between gap-[var(--space-2)]">
                      <dt className="text-[var(--ui-text-muted)]">{copy.ends}</dt>
                      <dd className="font-semibold text-[var(--ui-text)]">
                        {schedule.remainingLabel
                          ? `${schedule.endLabel} · ${schedule.remainingLabel}`
                          : schedule.endLabel}
                      </dd>
                    </div>
                  )}
                </dl>
              </section>

              <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
                <h6 className="mb-[var(--space-3)] font-display text-sm font-semibold text-[var(--ui-text)]">
                  {copy.against}
                </h6>

                <dl className="flex flex-col gap-[var(--space-2)] text-xs">
                  <div className="flex items-center justify-between gap-[var(--space-2)]">
                    <dt className="text-[var(--ui-text-muted)]">{copy.ltv}</dt>
                    <dd data-testid="re-loan-ltv" className="font-semibold text-[var(--ui-text)]">
                      {formatPercent(loan.ltv)}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between gap-[var(--space-2)]">
                    <dt className="text-[var(--ui-text-muted)]">{copy.netValue}</dt>
                    <dd
                      data-testid="re-loan-net-value"
                      className="font-semibold text-[var(--ui-text)]"
                    >
                      {formatCompactRupees(netValue)}
                    </dd>
                  </div>
                </dl>

                <p className="mt-[var(--space-3)] rounded-[var(--radius-md)] bg-[var(--ui-card)] p-[var(--space-3)] text-xs text-[var(--ui-text-muted)]">
                  {copy.principal}
                </p>
              </section>
            </div>
          </div>
        );
      })}
    </div>
  );
}
