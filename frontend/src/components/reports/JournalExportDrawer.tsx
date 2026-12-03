import { useEffect, useId, useMemo, useRef, useState } from "react";
import { Check, X } from "lucide-react";
import { listNotes, listTypes } from "../../features/journal/api";
import type { JournalType, NoteLink } from "../../features/journal/types";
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
  onTotalCount?: (count: number) => void;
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
  onCreated, onTotalCount,
}: JournalExportDrawerProps) {
  const titleId = useId();
  const [which, setWhich] = useState<JournalWhich>("view");
  const [typeChoice, setTypeChoice] = useState("");
  const [tagChoice, setTagChoice] = useState("");
  const [linkChoice, setLinkChoice] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [typeOptions, setTypeOptions] = useState<JournalType[]>([]);
  const [tagOptions, setTagOptions] = useState<string[]>([]);
  const [fundOptions, setFundOptions] = useState<NoteLink[]>([]);
  const [chapter, setChapter] = useState(true);
  const [tagIndex, setTagIndex] = useState(true);
  const [fundSnapshots, setFundSnapshots] = useState(true);
  const [versions, setVersions] = useState(false);
  const [failed, setFailed] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useRestoreFocus(open);

  useEffect(() => {
    if (!open) {
      setTypeChoice("");
      setTagChoice("");
      setLinkChoice("");
      setDateFrom("");
      setDateTo("");
      return;
    }
    let active = true;
    Promise.all([
      listTypes().catch(() => [] as JournalType[]),
      listNotes().catch(() => []),
    ]).then(([loadedTypes, loadedNotes]) => {
      if (!active) return;
      onTotalCount?.(loadedNotes.length);
      setTypeOptions(loadedTypes.filter((t) => !t.archived_at));
      const tagsSet = new Set<string>();
      const fundsMap = new Map<string, NoteLink>();
      for (const note of loadedNotes) {
        for (const tag of note.tags ?? []) {
          if (tag) tagsSet.add(tag);
        }
        for (const link of note.links ?? []) {
          const key = `${link.kind}:${link.target_id}`;
          if (!fundsMap.has(key)) {
            fundsMap.set(key, link);
          }
        }
      }
      setTagOptions(Array.from(tagsSet).sort((a, b) => a.localeCompare(b)));
      setFundOptions(
        Array.from(fundsMap.values()).sort((a, b) =>
          (a.label ?? a.target_id).localeCompare(b.label ?? b.target_id),
        ),
      );
    });
    return () => {
      active = false;
    };
  }, [open, onTotalCount]);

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

  const narrowFilter = useMemo(() => {
    const next: Record<string, unknown> = {};
    if (typeChoice.startsWith("builtin:")) {
      next.type_key = typeChoice.slice("builtin:".length);
    } else if (typeChoice.startsWith("custom:")) {
      next.custom_type_id = typeChoice.slice("custom:".length);
    }
    if (tagChoice) {
      next.tag = tagChoice;
    }
    if (linkChoice) {
      const matched = fundOptions.find((l) => `${l.kind}:${l.target_id}` === linkChoice);
      if (matched) {
        next.link = { kind: matched.kind, target_id: matched.target_id };
      }
    }
    if (dateFrom) {
      next.date_from = dateFrom;
    }
    if (dateTo) {
      next.date_to = dateTo;
    }
    return next;
  }, [typeChoice, tagChoice, linkChoice, dateFrom, dateTo, fundOptions]);

  const hasNarrowFilter = Object.keys(narrowFilter).length > 0;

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
    setSubmitting(true); setFailed(false);
    try {
      const baseFilter: Record<string, unknown> = which === "view" ? { ...filter } : {};
      if ("type_key" in narrowFilter) delete baseFilter.custom_type_id;
      if ("custom_type_id" in narrowFilter) delete baseFilter.type_key;
      const mergedFilter = { ...baseFilter, ...narrowFilter };

      const job = await createReport("journal", {
        which,
        filter: mergedFilter,
        note_ids: which === "selected" ? selectedIds : [],
        chapter,
        tag_index: tagIndex,
        fund_snapshots: fundSnapshots,
        versions,
      });
      onCreated?.(job);
    } catch {
      setFailed(true);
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
        {failed && <div role="alert">{REPORTS_COPY.failed}</div>}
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
                className={styles.srOnly}
                aria-label={currentViewLabel}
                checked={which === "view"}
                onChange={() => setWhich("view")}
              />
              <span
                aria-hidden="true"
                className={`${styles.radioCircle} ${which === "view" ? styles.radioCircleOn : ""}`}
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
                className={styles.srOnly}
                aria-label={selectedNotesLabel}
                checked={which === "selected"}
                disabled={selectedIds.length === 0}
                onChange={() => setWhich("selected")}
              />
              <span
                aria-hidden="true"
                className={`${styles.radioCircle} ${which === "selected" ? styles.radioCircleOn : ""}`}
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
                className={styles.srOnly}
                aria-label={allNotesLabel}
                checked={which === "all"}
                onChange={() => setWhich("all")}
              />
              <span
                aria-hidden="true"
                className={`${styles.radioCircle} ${which === "all" ? styles.radioCircleOn : ""}`}
              />
              <div className={styles.checkTitle}>{allNotesLabel}</div>
            </label>
          </div>
        </div>

        <div className={styles.field} data-testid="mf-rp-narrow">
          <span className={styles.lbl}>{REPORTS_COPY.narrow}</span>
          <div className={styles.narrowChips}>
            <span className={`${styles.xs} ${styles.mu}`}>{REPORTS_COPY.tags}</span>
            {tagOptions.map((tag) => {
              const active = tagChoice === tag;
              return (
                <button
                  key={tag}
                  type="button"
                  aria-pressed={active}
                  className={`${styles.chip} ${styles.chipBtn} ${active ? styles.kPos : styles.kM}`}
                  onClick={() => setTagChoice(active ? "" : tag)}
                >
                  {`#${tag}`}
                </button>
              );
            })}
            <span className={`${styles.xs} ${styles.mu}`} style={{ marginLeft: tagOptions.length > 0 ? 6 : 0 }}>
              {REPORTS_COPY.type}
            </span>
            {typeOptions.map((t) => {
              const value = t.key === "custom" && t.id ? `custom:${t.id}` : `builtin:${t.key}`;
              const active = typeChoice === value;
              return (
                <button
                  key={value}
                  type="button"
                  aria-pressed={active}
                  className={`${styles.chip} ${styles.chipBtn} ${active ? styles.kPos : styles.kM}`}
                  onClick={() => setTypeChoice(active ? "" : value)}
                >
                  {t.label}
                </button>
              );
            })}
          </div>

          <select
            className={styles.srOnly}
            aria-label={REPORTS_COPY.type}
            value={typeChoice}
            onChange={(e) => setTypeChoice(e.target.value)}
          >
            <option value="">{REPORTS_COPY.all}</option>
            {typeOptions.map((t) => {
              const value = t.key === "custom" && t.id ? `custom:${t.id}` : `builtin:${t.key}`;
              return (
                <option key={value} value={value}>
                  {t.label}
                </option>
              );
            })}
          </select>

          <select
            className={styles.srOnly}
            aria-label={REPORTS_COPY.tags}
            value={tagChoice}
            onChange={(e) => setTagChoice(e.target.value)}
          >
            <option value="">{REPORTS_COPY.all}</option>
            {tagOptions.map((tag) => (
              <option key={tag} value={tag}>
                {`#${tag}`}
              </option>
            ))}
          </select>

          <div className={styles.narrowPickers}>
            <div className={styles.narrowDateGroup}>
              <span className={`${styles.xs} ${styles.mu}`}>{REPORTS_COPY.dates}</span>
              <input
                type="date"
                className={`${styles.inp} ${styles.inpCompact}`}
                data-testid="mf-rp-date-from"
                aria-label={`${REPORTS_COPY.dates} from`}
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
              />
              <input
                type="date"
                className={`${styles.inp} ${styles.inpCompact}`}
                data-testid="mf-rp-date-to"
                aria-label={`${REPORTS_COPY.dates} to`}
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
              />
            </div>

            <label className={styles.narrowFundGroup}>
              <span className={`${styles.xs} ${styles.mu}`}>{REPORTS_COPY.funds}</span>
              <select
                className={`${styles.inp} ${styles.inpCompact}`}
                aria-label={REPORTS_COPY.funds}
                value={linkChoice}
                onChange={(e) => setLinkChoice(e.target.value)}
              >
                <option value="">{REPORTS_COPY.all}</option>
                {fundOptions.map((link) => {
                  const value = `${link.kind}:${link.target_id}`;
                  return (
                    <option key={value} value={value}>
                      {link.label ?? link.target_id}
                    </option>
                  );
                })}
              </select>
            </label>
          </div>
        </div>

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
              <div>
                <div className={styles.checkTitle}>{REPORTS_COPY.tagIndex}</div>
                <div className={styles.checkNote}>{REPORTS_COPY.tagIndexHint}</div>
              </div>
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
              <div>
                <div className={styles.checkTitle}>{REPORTS_COPY.snapshots}</div>
                <div className={styles.checkNote}>{REPORTS_COPY.snapshotsHint}</div>
              </div>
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
            {!hasNarrowFilter &&
              REPORTS_COPY.journalSize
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
