import { useEffect, useId, useRef, useState } from "react";
import { Check, Lock, X } from "lucide-react";
import { ApiError } from "../../lib/apiClient";
import { createReport } from "../../lib/reports/reportsApi";
import type { ReportJob } from "../../lib/reports/reportsTypes";
import { REPORT_SECTIONS, REPORTS_COPY } from "./reportsCopy";
import styles from "./reports.module.css";

export interface ReportMemberOption {
  id: string;
  name: string;
}

export interface CreateTaxReportDialogProps {
  open: boolean;
  members: ReportMemberOption[];
  availableYears: string[];
  taxYear: string;
  scope: string;
  ruleVersion: string;
  // Tax D3: false when an Owner changed the rules after the CA review.
  rulesCaReviewed?: boolean;
  onClose: () => void;
  onCreated?: (job: ReportJob) => void;
}

const OPTIONAL_SECTION_IDS = REPORT_SECTIONS.filter((s) => !("required" in s && s.required)).map((s) => s.id);

function formatTaxYearLabel(taxYear: string): string {
  const parts = taxYear.split("-");
  if (parts.length !== 2) return taxYear;
  const start = parts[0];
  const endShort = parts[1];
  const end = endShort.length === 2 ? `${start.slice(0, 2)}${endShort}` : endShort;
  return REPORTS_COPY.year
    .replace("{year}", taxYear)
    .replace("{start}", start)
    .replace("{end}", end);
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

export function CreateTaxReportDialog({
  open,
  members,
  availableYears,
  taxYear,
  scope,
  ruleVersion,
  rulesCaReviewed = true,
  onClose,
  onCreated,
}: CreateTaxReportDialogProps) {
  const titleId = useId();
  const yearId = useId();
  const [selectedYear, setSelectedYear] = useState(taxYear);
  const [selectedFor, setSelectedFor] = useState(
    members.length === 1 ? members[0].id : scope,
  );
  const [selectedSections, setSelectedSections] = useState<string[]>(OPTIONAL_SECTION_IDS);
  const [showFolios, setShowFolios] = useState(false);
  const [unknownApart, setUnknownApart] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useRestoreFocus(open);

  useEffect(() => {
    setSelectedYear(taxYear);
  }, [taxYear]);

  useEffect(() => {
    setSelectedFor(members.length === 1 ? members[0].id : scope);
  }, [scope, members]);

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

  function toggleSection(id: string, required?: boolean) {
    if (required) return;
    setSelectedSections((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return OPTIONAL_SECTION_IDS.filter((item) => next.has(item));
    });
  }

  async function handleCreate() {
    if (submitting) return;
    setSubmitting(true);
    setErrorMessage(null);
    try {
      const job = await createReport("tax", {
        tax_year: selectedYear,
        for: selectedFor,
        sections: selectedSections,
        show_folios: showFolios,
        unknown_apart: unknownApart,
      });
      onCreated?.(job);
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setErrorMessage("A report is already being created. Please wait for it to finish.");
      } else if (error instanceof ApiError && error.status === 429) {
        setErrorMessage("Too many report requests. Please wait a moment and try again.");
      } else {
        setErrorMessage(REPORTS_COPY.failed);
      }
    } finally {
      setSubmitting(false);
    }
  }

  const rulesLabel = (rulesCaReviewed ? REPORTS_COPY.rules : REPORTS_COPY.rulesChanged).replace("{version}", ruleVersion);

  return (
    <>
      <div className={styles.backdrop} aria-hidden="true" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        data-testid="mf-rp-dialog"
        className={styles.dlg}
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
              {REPORTS_COPY.taxTitle}
            </h2>
            <p className={styles.subtitle}>{REPORTS_COPY.taxIntro}</p>
          </div>
          <button
            type="button"
            data-clickable="" data-effect="open"
            className={styles.closeBtn}
            aria-label={REPORTS_COPY.cancel}
            onClick={onClose}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <div className={styles.grid2}>
          <div className={styles.field}>
            <label htmlFor={yearId} className={styles.lblPlain}>
              {REPORTS_COPY.taxYear}
            </label>
            <select
              id={yearId}
              data-testid="mf-rp-year"
              className={styles.inp}
              value={selectedYear}
              onChange={(e) => setSelectedYear(e.target.value)}
            >
              {availableYears.map((yr) => (
                <option key={yr} value={yr}>
                  {formatTaxYearLabel(yr)}
                </option>
              ))}
            </select>
          </div>

          <div className={styles.field}>
            <span className={styles.lblPlain}>{REPORTS_COPY.for}</span>
            <div className={styles.seg} role="radiogroup" aria-label={REPORTS_COPY.for} data-testid="mf-rp-for">
              {members.length > 1 && (
                <button
                  type="button"
                  data-clickable="" data-effect="select"
                  role="radio"
                  aria-checked={selectedFor === "family"}
                  className={`${styles.segBtn} ${selectedFor === "family" ? styles.segBtnActive : ""}`}
                  onClick={() => setSelectedFor("family")}
                >
                  {REPORTS_COPY.family}
                </button>
              )}
              {members.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  data-clickable="" data-effect="select"
                  role="radio"
                  aria-checked={selectedFor === m.id}
                  className={`${styles.segBtn} ${selectedFor === m.id ? styles.segBtnActive : ""}`}
                  onClick={() => setSelectedFor(m.id)}
                >
                  {m.name}
                </button>
              ))}
            </div>
            {selectedFor === "family" && members.length > 1 && (
              <span className={styles.hint}>{REPORTS_COPY.familyHint}</span>
            )}
          </div>
        </div>

        <div className={styles.field}>
          <span className={styles.lbl}>{REPORTS_COPY.sections}</span>
          <div className={styles.sectionList}>
            {REPORT_SECTIONS.map((sec) => {
              const required = "required" in sec && Boolean(sec.required);
              const checked = required || selectedSections.includes(sec.id);
              return (
                <label
                  key={sec.id}
                  className={`${styles.checkRow} ${required ? styles.checkRowDisabled : ""}`}
                >
                  <input
                    type="checkbox"
                    className={styles.srOnly}
                    data-testid={`mf-rp-section-${sec.id}`}
                    checked={checked}
                    aria-disabled={required ? "true" : undefined}
                    readOnly={required}
                    onChange={() => toggleSection(sec.id, required)}
                  />
                  <span aria-hidden="true" className={`${styles.tick} ${checked ? styles.tickOn : ""}`}>
                    {checked && <Check size={11} strokeWidth={2.5} />}
                  </span>
                  <div>
                    <div className={styles.checkTitle}>
                      {sec.title}
                      {required && (
                        <>
                          {" "}
                          <Lock size={11} aria-hidden="true" style={{ display: "inline", verticalAlign: "-1px" }} />
                        </>
                      )}
                    </div>
                    {sec.note && <div className={styles.checkNote}>{sec.note}</div>}
                  </div>
                </label>
              );
            })}
          </div>
        </div>

        <div className={styles.grid2}>
          <label className={styles.checkRow}>
            <input
              type="checkbox"
              className={styles.srOnly}
              data-testid="mf-rp-folios"
              checked={showFolios}
              onChange={(e) => setShowFolios(e.target.checked)}
            />
            <span aria-hidden="true" className={`${styles.tick} ${showFolios ? styles.tickOn : ""}`}>
              {showFolios && <Check size={11} strokeWidth={2.5} />}
            </span>
            <span className={styles.checkTitle}>{REPORTS_COPY.folios}</span>
          </label>

          <label className={styles.checkRow}>
            <input
              type="checkbox"
              className={styles.srOnly}
              data-testid="mf-rp-unknown-apart"
              checked={unknownApart}
              onChange={(e) => setUnknownApart(e.target.checked)}
            />
            <span aria-hidden="true" className={`${styles.tick} ${unknownApart ? styles.tickOn : ""}`}>
              {unknownApart && <Check size={11} strokeWidth={2.5} />}
            </span>
            <div>
              <div className={styles.checkTitle}>{REPORTS_COPY.unknownApart}</div>
              <div className={styles.checkNote}>{REPORTS_COPY.unknownHint}</div>
            </div>
          </label>
        </div>

        {errorMessage && (
          <div role="alert" data-testid="qf-report-error" className={styles.hint} style={{ color: "var(--neg-text)" }}>
            {errorMessage}
          </div>
        )}

        <div className={styles.footer}>
          <span className={`${styles.xs} ${styles.mu} ${styles.footerSpacer}`}>{rulesLabel}</span>
          <button
            type="button"
            data-clickable="" data-effect="open"
            className={`${styles.btn} ${styles.btnQ}`}
            onClick={onClose}
          >
            {REPORTS_COPY.cancel}
          </button>
          <button
            type="button"
            data-clickable="" data-effect="open"
            data-testid="mf-rp-create"
            className={styles.btn}
            disabled={submitting}
            onClick={handleCreate}
          >
            {REPORTS_COPY.create}
          </button>
        </div>
      </div>
    </>
  );
}
