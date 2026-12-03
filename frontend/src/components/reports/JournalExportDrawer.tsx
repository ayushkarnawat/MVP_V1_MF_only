import { useEffect, useId, useRef, useState } from "react";
import { Check, X } from "lucide-react";
import { createReport } from "../../lib/reports/reportsApi";
import type { ReportJob } from "../../lib/reports/reportsTypes";
import { REPORTS_COPY } from "./reportsCopy";
import styles from "./reports.module.css";

export type JournalWhich = "view" | "selected" | "all";

export interface JournalExportDrawerProps {
  open: boolean;
  filter: Record<string, unknown>;
  viewCount: number;
  totalCount: number;
  selectedIds: string[];
  onClose: () => void;
  onCreated?: (job: ReportJob) => void;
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

function formatFilterChip(filter: Record<string, unknown>): string | null {
  const typeKey = typeof filter.type_key === "string" ? filter.type_key : null;
  const tag = typeof filter.tag === "string" ? filter.tag : null;
  if (!typeKey && !tag) return null;
  const typeLabel =
    typeKey === "fund_note"
      ? REPORTS_COPY.fundNote
      : typeKey === "advisor"
        ? REPORTS_COPY.advisor
        : typeKey ?? REPORTS_COPY.all;
  if (typeKey && tag) {
    return REPORTS_COPY.viewFilter.replace("{type}", typeLabel).replace("{tag}", tag);
  }
  return typeKey ? `${REPORTS_COPY.type}: ${typeLabel}` : `#${tag}`;
}

export function JournalExportDrawer({
  open,
  filter,
  viewCount,
  totalCount,
  selectedIds,
  onClose,
  onCreated,
}: JournalExportDrawerProps) {
  const titleId = useId();
  const [which, setWhich] = useState<JournalWhich>("view");
  const [chapter, setChapter] = useState(true);
  const [tagIndex, setTagIndex] = useState(true);
  const [fundSnapshots, setFundSnapshots] = useState(true);
  const [versions, setVersions] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useRestoreFocus(open);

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

  const currentViewLabel = REPORTS_COPY.currentView.replace("{n}", String(viewCount));
  const selectedNotesLabel = REPORTS_COPY.selectedNotes.replace("{n}", String(selectedIds.length));
  const allNotesLabel = REPORTS_COPY.allNotes.replace("{n}", String(totalCount));
  const filterChip = formatFilterChip(filter);

  const noteCount =
    which === "view" ? viewCount : which === "selected" ? selectedIds.length : totalCount;
  const approxPages = Math.max(1, Math.ceil(noteCount * 0.6));

  async function handleCreate() {
    if (submitting) return;
    setSubmitting(true);
    try {
      const job = await createReport("journal", {
        which,
        filter: which === "view" ? filter : {},
        note_ids: which === "selected" ? selectedIds : [],
        chapter,
        tag_index: tagIndex,
        fund_snapshots: fundSnapshots,
        versions,
      });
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
        data-testid="mf-rp-journal-drawer"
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
              {REPORTS_COPY.journalTitle}
            </h2>
            <p className={styles.subtitle}>{REPORTS_COPY.journalIntro}</p>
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
          <span className={styles.lbl}>{REPORTS_COPY.whichNotes}</span>
          <div className={styles.sectionList} data-testid="mf-rp-which">
            <label
              className={`${styles.radioCard} ${which === "view" ? styles.radioCardSelected : ""}`}
            >
              <input
                type="radio"
                name="journal-which"
                value="view"
                aria-label={currentViewLabel}
                checked={which === "view"}
                onChange={() => setWhich("view")}
              />
              <div>
                <div className={styles.checkTitle}>{currentViewLabel}</div>
                {filterChip && (
                  <div className={styles.chipRow} style={{ marginTop: 6 }}>
                    <span className={`${styles.chip} ${styles.kPos}`}>{filterChip}</span>
                  </div>
                )}
              </div>
            </label>

            <label
              className={`${styles.radioCard} ${which === "selected" ? styles.radioCardSelected : ""}`}
            >
              <input
                type="radio"
                name="journal-which"
                value="selected"
                aria-label={selectedNotesLabel}
                checked={which === "selected"}
                disabled={selectedIds.length === 0}
                onChange={() => setWhich("selected")}
              />
              <div className={styles.checkTitle}>{selectedNotesLabel}</div>
            </label>

            <label
              className={`${styles.radioCard} ${which === "all" ? styles.radioCardSelected : ""}`}
            >
              <input
                type="radio"
                name="journal-which"
                value="all"
                aria-label={allNotesLabel}
                checked={which === "all"}
                onChange={() => setWhich("all")}
              />
              <div className={styles.checkTitle}>{allNotesLabel}</div>
            </label>
          </div>
        </div>

        <hr className={styles.divider} />

        <div className={styles.field}>
          <span className={styles.lbl}>{REPORTS_COPY.layout}</span>
          <div className={styles.sectionList}>
            <label className={styles.checkRow}>
              <input
                type="checkbox"
                className={styles.srOnly}
                checked={chapter}
                onChange={(e) => setChapter(e.target.checked)}
              />
              <span aria-hidden="true" className={`${styles.tick} ${chapter ? styles.tickOn : ""}`}>
                {chapter && <Check size={11} strokeWidth={2.5} />}
              </span>
              <span className={styles.checkTitle}>{REPORTS_COPY.chapter}</span>
            </label>

            <label className={styles.checkRow}>
              <input
                type="checkbox"
                className={styles.srOnly}
                checked={tagIndex}
                onChange={(e) => setTagIndex(e.target.checked)}
              />
              <span aria-hidden="true" className={`${styles.tick} ${tagIndex ? styles.tickOn : ""}`}>
                {tagIndex && <Check size={11} strokeWidth={2.5} />}
              </span>
              <span>
                <span className={styles.checkTitle}>{REPORTS_COPY.tagIndex}</span>
                <span className={styles.checkNote}> — {REPORTS_COPY.tagIndexHint}</span>
              </span>
            </label>

            <label className={styles.checkRow}>
              <input
                type="checkbox"
                className={styles.srOnly}
                checked={fundSnapshots}
                onChange={(e) => setFundSnapshots(e.target.checked)}
              />
              <span aria-hidden="true" className={`${styles.tick} ${fundSnapshots ? styles.tickOn : ""}`}>
                {fundSnapshots && <Check size={11} strokeWidth={2.5} />}
              </span>
              <span>
                <span className={styles.checkTitle}>{REPORTS_COPY.snapshots}</span>
                <span className={styles.checkNote}> — {REPORTS_COPY.snapshotsHint}</span>
              </span>
            </label>

            <label className={styles.checkRow}>
              <input
                type="checkbox"
                className={styles.srOnly}
                checked={versions}
                onChange={(e) => setVersions(e.target.checked)}
              />
              <span aria-hidden="true" className={`${styles.tick} ${versions ? styles.tickOn : ""}`}>
                {versions && <Check size={11} strokeWidth={2.5} />}
              </span>
              <span className={styles.checkTitle}>{REPORTS_COPY.versions}</span>
            </label>
          </div>
        </div>

        <div className={styles.footer}>
          <span className={`${styles.xs} ${styles.mu} ${styles.footerSpacer}`}>
            {REPORTS_COPY.journalSize
              .replace("{notes}", String(noteCount))
              .replace("{pages}", String(approxPages))}
          </span>
          <button type="button" className={`${styles.btn} ${styles.btnQ}`} onClick={onClose}>
            {REPORTS_COPY.cancel}
          </button>
          <button
            type="button"
            className={styles.btn}
            disabled={submitting}
            onClick={handleCreate}
          >
            {REPORTS_COPY.createPdf}
          </button>
        </div>
      </div>
    </>
  );
}
