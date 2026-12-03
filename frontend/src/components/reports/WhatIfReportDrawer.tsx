import { useEffect, useId, useRef, useState } from "react";
import { Check, Info, X } from "lucide-react";
import type { WhatIfRequest, WhatIfResult } from "../../features/mutual-funds/whatif/whatIfTypes";
import { createWhatIfReport } from "../../lib/reports/reportsApi";
import type { ReportJob } from "../../lib/reports/reportsTypes";
import { REPORTS_COPY } from "./reportsCopy";
import styles from "./reports.module.css";

export interface WhatIfReportDrawerProps {
  open: boolean;
  member: { id: string; name: string } | null;
  request: WhatIfRequest;
  response: WhatIfResult;
  monthLabel?: string;
  onClose: () => void;
  onCreated?: (job: ReportJob) => void;
}

function shortFundName(name: string): string {
  return name.trim().split(/\s+/)[0] || name;
}

function useRestoreFocus(open: boolean) {
  const openerRef = useRef<HTMLElement | null>(null);
  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    return () => {
      openerRef.current?.focus();
    };
  }, [open]);
}

export function WhatIfReportDrawer({
  open,
  member,
  request,
  response,
  monthLabel,
  onClose,
  onCreated,
}: WhatIfReportDrawerProps) {
  const titleId = useId();
  const nameId = useId();

  const fromLabel = response.lots.map((l) => shortFundName(l.scheme_name)).join(" + ") || "Current";
  const toLabel = response.buy_amounts.map((b) => shortFundName(b.name)).join(" + ") || "New";
  const month =
    monthLabel ??
    new Date().toLocaleDateString("en-US", { month: "short", year: "numeric" });

  const defaultName = REPORTS_COPY.whatIfName
    .replace("{from}", fromLabel)
    .replace("{to}", toLabel)
    .replace("{month}", month);

  const [name, setName] = useState(defaultName);
  const [submitting, setSubmitting] = useState(false);

  useRestoreFocus(open);

  useEffect(() => {
    setName(defaultName);
  }, [defaultName]);

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const fromFullLabel = response.lots.map((l) => l.scheme_name).join(" + ") || "Current";
  const toFullLabel = response.buy_amounts.map((b) => b.name).join(" + ") || "New";
  const breakEvenPct = response.result?.break_even_pct ?? "0";
  const subtitle = REPORTS_COPY.whatIfSubtitle
    .replace("{from}", fromFullLabel)
    .replace("{to}", toFullLabel)
    .replace("{member}", member?.name ?? "")
    .replace("{years}", String(request.horizon_years));

  const contents = [
    { title: REPORTS_COPY.inputs, note: REPORTS_COPY.inputsHint },
    { title: REPORTS_COPY.costs, note: "" },
    { title: REPORTS_COPY.result.replace("{percent}", breakEvenPct), note: "" },
    { title: REPORTS_COPY.sensitivity, note: "" },
    { title: REPORTS_COPY.byYear, note: "" },
    { title: REPORTS_COPY.calculatorNote, note: REPORTS_COPY.alwaysIncluded },
  ];

  async function handleSave() {
    if (submitting || !name.trim()) return;
    setSubmitting(true);
    try {
      const job = await createWhatIfReport(request, name.trim());
      onCreated?.(job);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <div className={styles.backdrop} aria-hidden="true" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        data-testid="mf-rp-whatif-drawer"
        className={styles.drw}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            e.stopPropagation();
            onClose();
          }
        }}
      >
        <div className={styles.header}>
          <div>
            <h2 id={titleId} className={styles.title}>
              {REPORTS_COPY.whatIfTitle}
            </h2>
            <p className={styles.subtitle}>{subtitle}</p>
          </div>
          <button
            type="button"
            className={styles.closeBtn}
            aria-label={REPORTS_COPY.cancel}
            onClick={onClose}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <div className={styles.field}>
          <label htmlFor={nameId} className={styles.lblPlain}>
            {REPORTS_COPY.name}
          </label>
          <input
            id={nameId}
            type="text"
            data-testid="mf-rp-name"
            className={`${styles.inp} ${styles.inpCompact}`}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>

        <div className={styles.field}>
          <span className={styles.lbl}>{REPORTS_COPY.contents}</span>
          <div className={styles.cd}>
            <div className={styles.sectionList}>
              {contents.map((item) => (
                <div key={item.title} className={styles.checkRow} style={{ cursor: "default" }}>
                  <span aria-hidden="true" className={`${styles.tick} ${styles.tickOn}`}>
                    <Check size={11} strokeWidth={2.5} />
                  </span>
                  <span>
                    <span className={styles.checkTitle}>{item.title}</span>
                    {item.note && <span className={styles.checkNote}> — {item.note}</span>}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className={styles.infoBox}>
          <Info size={16} aria-hidden="true" className={styles.infoIcon} />
          <span>{REPORTS_COPY.journalSeparate}</span>
        </div>

        <div className={styles.footer}>
          <span className={styles.footerSpacer} />
          <button type="button" className={`${styles.btn} ${styles.btnQ}`} onClick={onClose}>
            {REPORTS_COPY.cancel}
          </button>
          <button
            type="button"
            className={styles.btn}
            disabled={submitting || !name.trim()}
            onClick={handleSave}
          >
            {REPORTS_COPY.saveReport}
          </button>
        </div>
      </div>
    </>
  );
}
