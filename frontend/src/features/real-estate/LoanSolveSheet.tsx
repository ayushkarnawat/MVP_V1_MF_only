import { useEffect, useId, useRef, useState } from "react";
import { Button } from "../../components/Button";
import { Modal } from "../../components/Modal";
import { formatDate, formatPercent, formatRupees } from "../../lib/format";
import { loanScheduleSummary } from "./LoanPanel";
import { realEstateLoanRentCopy } from "./realEstateLoanRentCopy";
import type { Loan, LoanSolveInitialValue, LoanSolveValues } from "./loanRent.props";

export interface LoanSolveSheetProps {
  open: boolean;
  propertyName?: string;
  lender?: string;
  initialValue: LoanSolveInitialValue;
  loan: Loan;
  onSolve: (known: Partial<LoanSolveValues>) => Promise<LoanSolveValues>;
  onSave: (solution: LoanSolveValues) => void;
  onKnowBalance?: () => void;
  onCancel: () => void;
}

type FieldKey = keyof LoanSolveValues;

function findBlankKey(v: LoanSolveInitialValue): FieldKey | null {
  if (v.amount === "") return "amount";
  if (v.emi === "") return "emi";
  if (v.rate === "") return "rate";
  if (v.months === null) return "months";
  return null;
}

function buildKnownExcept(
  target: FieldKey,
  vals: { amount: string; emi: string; rate: string; months: number | null },
): Partial<LoanSolveValues> | null {
  const known: Partial<LoanSolveValues> = {};
  if (target !== "amount") {
    if (!vals.amount.trim()) return null;
    known.amount = vals.amount;
  }
  if (target !== "emi") {
    if (!vals.emi.trim()) return null;
    known.emi = vals.emi;
  }
  if (target !== "rate") {
    if (!vals.rate.trim()) return null;
    known.rate = vals.rate;
  }
  if (target !== "months") {
    if (vals.months === null || Number.isNaN(vals.months)) return null;
    known.months = vals.months;
  }
  return known;
}

export function LoanSolveSheet({
  open,
  propertyName,
  lender,
  initialValue,
  loan,
  onSolve,
  onSave,
  onKnowBalance,
  onCancel,
}: LoanSolveSheetProps) {
  const copy = realEstateLoanRentCopy.solve;
  const lenderId = useId();
  const startId = useId();
  const amountId = useId();
  const emiId = useId();
  const rateId = useId();
  const tenureId = useId();
  const solvedDescId = useId();

  const [amount, setAmount] = useState(initialValue.amount);
  const [emi, setEmi] = useState(initialValue.emi);
  const [rate, setRate] = useState(initialValue.rate);
  const [months, setMonths] = useState<number | null>(initialValue.months);
  const [autoKey, setAutoKey] = useState<FieldKey | null>(() => findBlankKey(initialValue));
  const [hasSolved, setHasSolved] = useState(false);

  const onSolveRef = useRef(onSolve);
  onSolveRef.current = onSolve;
  const solveSeqRef = useRef(0);

  const runSolve = (
    target: FieldKey,
    vals: { amount: string; emi: string; rate: string; months: number | null },
  ) => {
    const known = buildKnownExcept(target, vals);
    if (!known) return;
    const seq = ++solveSeqRef.current;
    void onSolveRef.current(known).then((sol) => {
      if (solveSeqRef.current !== seq) return;
      if (target === "amount") setAmount(sol.amount);
      if (target === "emi") setEmi(sol.emi);
      if (target === "rate") setRate(sol.rate);
      if (target === "months") setMonths(sol.months);
      setAutoKey(target);
      setHasSolved(true);
    });
  };

  useEffect(() => {
    setAmount(initialValue.amount);
    setEmi(initialValue.emi);
    setRate(initialValue.rate);
    setMonths(initialValue.months);
    const blank = findBlankKey(initialValue);
    setAutoKey(blank);
    setHasSolved(false);
    if (open && blank) {
      runSolve(blank, initialValue);
    }
  }, [open, initialValue]);

  const handleFieldChange = (key: FieldKey, nextVal: string) => {
    const nextVals = {
      amount: key === "amount" ? nextVal : amount,
      emi: key === "emi" ? nextVal : emi,
      rate: key === "rate" ? nextVal : rate,
      months:
        key === "months"
          ? nextVal === ""
            ? null
            : parseInt(nextVal, 10)
          : months,
    };

    if (key === "amount") setAmount(nextVals.amount);
    if (key === "emi") setEmi(nextVals.emi);
    if (key === "rate") setRate(nextVals.rate);
    if (key === "months") setMonths(nextVals.months);

    if (autoKey && autoKey !== key) {
      runSolve(autoKey, nextVals);
    }
  };

  const handleSave = () => {
    onSave({
      amount,
      emi,
      rate,
      months: months ?? 0,
    });
  };

  const renderField = (
    key: FieldKey,
    id: string,
    label: string,
    value: string | number,
    options: { prefix?: string; suffix?: string; type: "text" | "number"; inputMode?: "decimal" },
  ) => {
    const isAuto = autoKey === key;
    return (
      <div className="flex flex-col gap-[var(--space-1)]">
        <label htmlFor={id} className="text-xs font-medium text-[var(--ui-text-muted)]">
          {label}
        </label>
        <div
          className={`flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] border px-[var(--space-3)] py-[var(--space-2)] ${
            isAuto
              ? "border-[var(--pos)] bg-[var(--pos-bg)] text-[var(--pos-text)]"
              : "border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)]"
          }`}
        >
          {options.prefix && (
            <span className="text-sm text-[var(--ui-text-muted)]" aria-hidden="true">
              {options.prefix}
            </span>
          )}
          <input
            id={id}
            type={options.type}
            inputMode={options.inputMode}
            value={value}
            aria-describedby={isAuto && hasSolved ? solvedDescId : undefined}
            onChange={(e) => handleFieldChange(key, e.target.value)}
            className="w-full bg-transparent text-sm font-medium outline-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
          />
          {options.suffix && (
            <span className="shrink-0 whitespace-nowrap text-xs text-[var(--ui-text-muted)]" aria-hidden="true">
              {options.suffix}
            </span>
          )}
          {isAuto && (
            <span className="shrink-0 rounded-full bg-[var(--pos-bg)] px-2 py-0.5 text-xs font-bold text-[var(--pos-text)]">
              {copy.auto}
            </span>
          )}
        </div>
        {isAuto && hasSolved && (
          <div id={solvedDescId} role="status" className="text-xs text-[var(--ui-text-muted)]">
            {copy.solved}
          </div>
        )}
      </div>
    );
  };

  const title = propertyName ? `${copy.titlePrefix} · ${propertyName}` : copy.titlePrefix;
  const schedule = loanScheduleSummary(loan.first_emi_date, loan.months, loan.as_on);
  const tenureSuffix =
    months !== null && months > 0 && months % 12 === 0
      ? `${copy.monthsUnit} · ${months / 12} ${copy.yearsUnit}`
      : copy.monthsUnit;

  return (
    <Modal variant="sheet" isOpen={open} onClose={onCancel} title={title}>
      <div className="flex flex-col gap-[var(--space-4)] font-body text-[var(--ui-text)]">
        <div className="grid grid-cols-1 gap-[var(--space-3)] sm:grid-cols-2">
          {lender !== undefined && (
            <div className="flex flex-col gap-[var(--space-1)]">
              <label htmlFor={lenderId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                {copy.lender}
              </label>
              <div className="flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[var(--ui-text)]">
                <input
                  id={lenderId}
                  type="text"
                  readOnly
                  value={lender}
                  className="w-full bg-transparent text-sm font-medium outline-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
                />
              </div>
            </div>
          )}
          {loan.first_emi_date && (
            <div className="flex flex-col gap-[var(--space-1)]">
              <label htmlFor={startId} className="text-xs font-medium text-[var(--ui-text-muted)]">
                {copy.start}
              </label>
              <div className="flex items-center gap-[var(--space-2)] rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-2)] text-[var(--ui-text)]">
                <input
                  id={startId}
                  type="text"
                  readOnly
                  value={formatDate(loan.first_emi_date)}
                  className="w-full bg-transparent text-sm font-medium outline-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
                />
              </div>
            </div>
          )}
          {renderField("amount", amountId, copy.amount, amount, {
            prefix: "₹",
            type: "text",
            inputMode: "decimal",
          })}
          {renderField("emi", emiId, copy.emi, emi, {
            prefix: "₹",
            type: "text",
            inputMode: "decimal",
          })}
          {renderField("rate", rateId, copy.rate, rate, {
            suffix: copy.rateUnit,
            type: "text",
            inputMode: "decimal",
          })}
          {renderField("months", tenureId, copy.tenure, months ?? "", {
            suffix: tenureSuffix,
            type: "number",
          })}
        </div>

        <div className="rounded-[var(--radius-md)] bg-[var(--ui-card)] p-[var(--space-3)] text-xs text-[var(--ui-text-muted)]">
          {schedule ? (
            <>
              {copy.afterEmis.replace("{n}", String(schedule.emisPaid))} {copy.outstandingAbout}{" "}
              <b>{formatRupees(loan.outstanding)}</b> · {loan.source_label} · {copy.endsPrefix}{" "}
              {schedule.endLabel} · {copy.ltv} {formatPercent(loan.ltv)}
            </>
          ) : (
            <>
              {copy.outstandingAboutCap} <b>{formatRupees(loan.outstanding)}</b> ·{" "}
              {loan.source_label} · {copy.ltv} {formatPercent(loan.ltv)}
            </>
          )}
        </div>

        <div className={`flex items-center gap-[var(--space-3)] ${onKnowBalance ? "justify-between" : "justify-end"}`}>
          {onKnowBalance && (
            <Button type="button" variant="secondary" onClick={onKnowBalance}>
              {copy.knowBalance}
            </Button>
          )}
          <Button type="button" variant="primary" onClick={handleSave}>
            {copy.save}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
