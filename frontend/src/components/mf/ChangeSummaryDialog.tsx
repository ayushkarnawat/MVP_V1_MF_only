import { useEffect, useId, useRef, useState } from "react";
import { AlertTriangle, Check } from "lucide-react";
import { Link } from "react-router";
import { formatDate, formatRupees } from "@/lib/format";
import { FR } from "@/lib/freshness/freshnessCopy";
import type { ChangeSummary } from "@/lib/freshness/types";
import styles from "./ChangeSummaryDialog.module.css";

export interface ChangeSummaryDialogProps {
  summaries: ChangeSummary[];
  onDone: () => void;
}

function formatDayMonthYear(iso: string | null): string | null {
  if (!iso) return null;
  const formatted = formatDate(iso).replace(/^0(\d)/, "$1");
  return formatted === "—" ? null : formatted;
}

function formatSignedRupees(value: string): { text: string; tone: "pos" | "neg" | "neutral" } {
  const formatted = formatRupees(value);
  if (formatted === "—" || formatted === "₹0") {
    return { text: formatted, tone: "neutral" };
  }
  if (formatted.startsWith("-")) {
    return { text: formatted, tone: "neg" };
  }
  return { text: `+${formatted}`, tone: "pos" };
}

export function ChangeSummaryDialog({ summaries, onDone }: ChangeSummaryDialogProps) {
  const [index, setIndex] = useState(0);
  const titleId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);

  const current = summaries[index];

  useEffect(() => {
    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    dialogRef.current?.focus();
    return () => {
      previousFocus?.focus();
    };
  }, [index]);

  if (!current) {
    return null;
  }

  const formattedTo = formatDayMonthYear(current.statement_to);
  const formattedReplaces = formatDayMonthYear(current.replaces_to);
  const valueChange = current.value_change !== null ? formatSignedRupees(current.value_change) : null;

  const handleDone = () => {
    if (index + 1 < summaries.length) {
      setIndex((prev) => prev + 1);
    } else {
      onDone();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key === "Escape") {
      e.stopPropagation();
      handleDone();
      return;
    }

    if (e.key === "Tab" && dialogRef.current) {
      const focusables = dialogRef.current.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])',
      );
      if (focusables.length === 0) {
        e.preventDefault();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (e.shiftKey && (document.activeElement === first || document.activeElement === dialogRef.current)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  };

  return (
    <>
      <div className={styles.overlay} aria-hidden="true" />
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        data-testid="mf-fr-cs-dialog"
        tabIndex={-1}
        className={styles.dialog}
        onKeyDown={handleKeyDown}
      >
        <span className={styles.iconTile}>
          <Check size={24} aria-hidden="true" />
        </span>

        <div>
          <h2 id={titleId} className={styles.title}>
            {FR.summaryTitle(current.member_name)}
          </h2>
          {formattedTo && formattedReplaces && (
            <div className={styles.subtitle}>
              {FR.summarySubtitle(formattedTo, formattedReplaces)}
            </div>
          )}
        </div>

        {current.new_transactions === 0 && formattedTo ? (
          <p className={styles.nothingNew}>{FR.nothingNew(formattedTo)}</p>
        ) : (
          <div>
            <div className={styles.eyebrow}>{FR.sinceLast}</div>

            <div data-testid="mf-fr-cs-row-new-transactions" className={styles.row}>
              <span>{FR.newTransactions}</span>
              <b className={styles.value}>{current.new_transactions}</b>
            </div>

            {current.new_funds.length > 0 && (
              <div data-testid="mf-fr-cs-row-new-fund" className={styles.row}>
                <span>{FR.newFund}</span>
                <b className={styles.value}>{current.new_funds.join(", ")}</b>
              </div>
            )}

            {valueChange && (
              <div data-testid="mf-fr-cs-row-value-change" className={styles.row}>
                <span>{FR.valueChange}</span>
                <b
                  className={
                    valueChange.tone === "pos"
                      ? `${styles.value} text-[var(--pos-text)]`
                      : valueChange.tone === "neg"
                        ? `${styles.value} text-[var(--neg-text)]`
                        : styles.value
                  }
                >
                  {valueChange.text}
                </b>
              </div>
            )}
          </div>
        )}

        {current.missing_folios.length > 0 && (
          <div data-testid="mf-fr-cs-missing" className={styles.missingBanner}>
            <AlertTriangle size={16} aria-hidden="true" className={styles.warnIcon} />
            <span>
              {current.missing_folios.map((folio, idx) => (
                <span key={`${folio.folio_masked}-${idx}`}>
                  {idx > 0 ? " " : null}
                  {FR.missingFolio(folio.folio_masked, folio.fund_name)}
                </span>
              ))}{" "}
              <Link to="/profile/folio-health" data-testid="mf-fr-cs-link" className={styles.link}>
                {FR.checkFolioHealth}
              </Link>
            </span>
          </div>
        )}

        <div className={styles.footer}>
          <button
            type="button"
            data-testid="mf-fr-cs-done"
            data-clickable="true"
            data-effect="close-change-summary"
            className={styles.doneBtn}
            onClick={handleDone}
          >
            {FR.done}
          </button>
        </div>
      </div>
    </>
  );
}
