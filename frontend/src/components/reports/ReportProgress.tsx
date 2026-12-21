import { useEffect, useId } from "react";
import { Link } from "react-router";
import { AlertCircle, FileText } from "lucide-react";
import type { ReportProgress as ReportProgressData, ReportStage, SavedReport } from "../../lib/reports/reportsTypes";
import { REPORTS_COPY, REPORTS_VAULT_PATH } from "./reportsCopy";
import styles from "./reports.module.css";

export interface ReportProgressProps {
  stage: ReportStage;
  progress: ReportProgressData;
  saved: SavedReport | null;
  onCancel: () => void;
  onRunInBackground?: () => void;
  onDownloadAgain: () => void;
  onDone: () => void;
  onTryAgain: () => void;
  taxYear?: string;
  ruleVersion?: string;
  aboutSeconds?: number;
}

export function ReportProgress({
  stage,
  progress,
  saved,
  onCancel,
  onRunInBackground,
  onDownloadAgain,
  onDone,
  onTryAgain,
  taxYear,
  ruleVersion,
  aboutSeconds = 20,
}: ReportProgressProps) {
  const titleId = useId();

  useEffect(() => {
    if (stage === "choose" || stage === "creating") return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onDone();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [stage, onDone]);

  if (stage === "choose") return null;

  if (stage === "creating") {
    const workingLine =
      taxYear && ruleVersion
        ? REPORTS_COPY.working.replace("{year}", taxYear).replace("{version}", ruleVersion)
        : null;

    return (
      <>
        <div className={styles.backdrop} aria-hidden="true" />
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby={titleId}
          aria-live="polite"
          data-testid="mf-rp-progress"
          className={`${styles.dlg} ${styles.dlgNarrow} ${styles.dlgCreating}`}
        >
          <div>
            <h2 id={titleId} className={styles.title}>
              {REPORTS_COPY.creating}
            </h2>
            {workingLine && <p className={styles.subtitle}>{workingLine}</p>}
          </div>

          <div className={styles.progressTrack} role="progressbar" aria-valuenow={Math.round(progress.percent)} aria-valuemin={0} aria-valuemax={100}>
            <div className={styles.progressFill} style={{ width: `${Math.min(100, Math.max(0, progress.percent))}%` }} />
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
            <span data-testid="mf-rp-progress-line" className={`${styles.xs} ${styles.mu}`}>
              {progress.line}
            </span>
            <span className={`${styles.xs} ${styles.mu}`}>
              {REPORTS_COPY.aboutTime.replace("{seconds}", String(aboutSeconds))}
            </span>
          </div>

          <p className={`${styles.xs} ${styles.mu}`} style={{ margin: 0 }}>
            {REPORTS_COPY.keepUsing}
          </p>

          <div className={styles.footer}>
            <span className={styles.footerSpacer} />
            {onRunInBackground && (
              <button
                type="button"
                data-testid="mf-rp-run-in-background"
                className={`${styles.btn} ${styles.btnQ}`}
                onClick={onRunInBackground}
              >
                {REPORTS_COPY.runInBackground}
              </button>
            )}
            <button type="button" className={`${styles.btn} ${styles.btnQ}`} onClick={onCancel}>
              {REPORTS_COPY.cancel}
            </button>
          </div>
        </div>
      </>
    );
  }

  if (stage === "failed") {
    return (
      <>
        <div className={styles.backdrop} aria-hidden="true" onClick={onDone} />
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby={titleId}
          className={`${styles.dlg} ${styles.dlgNarrow} ${styles.dlgCreating}`}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              e.stopPropagation();
              onDone();
            }
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <AlertCircle size={20} style={{ color: "var(--neg-text, #c1272d)", flexShrink: 0 }} aria-hidden="true" />
            <h2 id={titleId} className={styles.title}>
              {REPORTS_COPY.failed}
            </h2>
          </div>

          <div className={styles.footer}>
            <span className={styles.footerSpacer} />
            <button type="button" className={`${styles.btn} ${styles.btnQ}`} onClick={onDone}>
              {REPORTS_COPY.cancel}
            </button>
            <button type="button" className={styles.btn} onClick={onTryAgain}>
              {REPORTS_COPY.tryAgain}
            </button>
          </div>
        </div>
      </>
    );
  }

  // stage === "saved"
  return (
    <>
      <div className={styles.backdrop} aria-hidden="true" onClick={onDone} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        data-testid="mf-rp-saved"
        className={`${styles.dlg} ${styles.dlgNarrow} ${styles.dlgSaved}`}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            e.stopPropagation();
            onDone();
          }
        }}
      >
        {saved?.vaultFull ? (
          <div className={styles.warnBox}>
            <span id={titleId}>{REPORTS_COPY.vaultFull}</span>
            <Link to="/portfolio/mutual-funds/vault" className={`${styles.btn} ${styles.btnO}`}>
              {REPORTS_COPY.freeUpSpace}
            </Link>
          </div>
        ) : (
          <h2 id={titleId} className={styles.title}>
            {REPORTS_COPY.saved}
          </h2>
        )}

        {saved && (
          <div className={styles.cd}>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <FileText size={18} aria-hidden="true" style={{ color: "var(--ui-text-muted)", flexShrink: 0 }} />
              <span style={{ fontSize: 12.5, fontWeight: 600, wordBreak: "break-word" }}>
                {saved.fileName}
              </span>
            </div>
            {saved.chips.length > 0 && (
              <div className={styles.chipRow}>
                {saved.chips.map((chip) => (
                  <span key={chip} data-testid="mf-rp-chip" className={`${styles.chip} ${styles.kM}`}>
                    {chip}
                  </span>
                ))}
              </div>
            )}
          </div>
        )}

        {!saved?.vaultFull && (
          <p className={styles.subtitle} style={{ margin: 0 }}>
            {REPORTS_COPY.downloaded}{" "}
            <span className={styles.lnk}>{REPORTS_COPY.vaultReports}</span>
            {REPORTS_COPY.savedEnd}
          </p>
        )}

        <div className={styles.footer}>
          <button
            type="button"
            data-testid="mf-rp-download-again"
            className={`${styles.btn} ${styles.btnQ}`}
            onClick={onDownloadAgain}
          >
            {REPORTS_COPY.downloadAgain}
          </button>
          <Link
            to={REPORTS_VAULT_PATH}
            data-testid="mf-rp-open-vault"
            className={`${styles.btn} ${styles.btnO}`}
            style={{ marginLeft: "auto" }}
          >
            {REPORTS_COPY.openVault}
          </Link>
          <button
            type="button"
            data-testid="mf-rp-done"
            className={styles.btn}
            onClick={onDone}
          >
            {REPORTS_COPY.done}
          </button>
        </div>
      </div>
    </>
  );
}
