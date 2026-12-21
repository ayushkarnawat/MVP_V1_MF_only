import { useEffect, useRef, useState } from "react";
import { AlertTriangle, Check } from "lucide-react";
import { Link } from "react-router";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogTitle,
} from "@/components/ui/dialog";
import { formatDate, formatRupees } from "@/lib/format";
import { FR } from "@/lib/freshness/freshnessCopy";
import type { ChangeSummary } from "@/lib/freshness/types";
import { paths } from "@/shell/nav/paths";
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
  const dialogRef = useRef<HTMLDivElement>(null);

  const current = summaries[index];

  useEffect(() => {
    if (current) {
      dialogRef.current?.focus();
    }
  }, [index, current]);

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

  return (
    <Dialog open onOpenChange={(open) => { if (!open) handleDone(); }}>
      <DialogContent
        ref={dialogRef}
        hideClose
        aria-modal="true"
        tabIndex={-1}
        data-testid="mf-fr-cs-dialog"
        {...(!(formattedTo && formattedReplaces) ? { "aria-describedby": undefined } : {})}
        className={styles.dialog}
        onOpenAutoFocus={(e) => {
          e.preventDefault();
          dialogRef.current?.focus();
        }}
        onEscapeKeyDown={(e) => {
          e.preventDefault();
          handleDone();
        }}
      >
        <span className={styles.iconTile}>
          <Check size={24} aria-hidden="true" />
        </span>

        <div>
          <DialogTitle className={`${styles.title} !leading-[1.3]`}>
            {FR.summaryTitle(current.member_name)}
          </DialogTitle>
          {formattedTo && formattedReplaces && (
            <DialogDescription className={styles.subtitle}>
              {FR.summarySubtitle(formattedTo, formattedReplaces)}
            </DialogDescription>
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

            {current.new_funds.length > 0 && (() => {
              const heading = FR.newFunds(current.new_funds.length);
              const canScroll = current.new_funds.length > 6;
              return (
                <div data-testid="mf-fr-cs-row-new-fund" className={styles.newFundsBlock}>
                  <div className={styles.newFundsHeader}>
                    <span className={styles.newFundsHeading}>{heading}</span>
                    {canScroll && (
                      <span className={styles.scrollHint}>{FR.scrollForMore}</span>
                    )}
                  </div>
                  <ul
                    className={styles.newFundsList}
                    aria-label={heading}
                    tabIndex={canScroll ? 0 : undefined}
                  >
                    {current.new_funds.map((fund, idx) => (
                      <li
                        key={`${idx}-${fund}`}
                        data-testid="mf-fr-cs-new-fund-item"
                        className={styles.newFundItem}
                      >
                        <span className={styles.newFundDot} aria-hidden="true" />
                        <span className={styles.newFundName}>{fund}</span>
                      </li>
                    ))}
                  </ul>
                  <div className={styles.newFundsNote}>{FR.newFundsNote}</div>
                </div>
              );
            })()}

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
              <Link to={paths.profileFolioHealth()} data-testid="mf-fr-cs-link" className={styles.link}>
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
      </DialogContent>
    </Dialog>
  );
}
