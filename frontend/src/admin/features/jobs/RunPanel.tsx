import { type KeyboardEvent, useEffect, useId, useRef, useState } from "react";
import type { JobRow, RunRow } from "../../lib/adminTypes";
import { formatStamp, formatTook } from "../../lib/istTime";
import { fetchRuns } from "./jobsApi";
import { jobsCopy } from "./jobsCopy";

interface RunPanelProps {
  job: JobRow;
  onClose: () => void;
}

export function RunPanel({ job, onClose }: RunPanelProps) {
  const titleId = useId();
  const closeRef = useRef<HTMLButtonElement>(null);
  const [runs, setRuns] = useState<RunRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const prev = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    closeRef.current?.focus();
    let cancelled = false;
    fetchRuns(job.job)
      .then(result => {
        if (!cancelled) setRuns(result.rows);
      })
      .catch(err => {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      cancelled = true;
      prev?.focus();
    };
  }, [job.job]);

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      onClose();
    }
  }

  return (
    <div className="mf-ad-jobs-drw-wrap">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        data-testid="mf-ad-runpanel"
        className="mf-ad-jobs-drw"
        onKeyDown={handleKeyDown}
      >
        <div className="mf-ad-jobs-dlg-head">
          <h2 id={titleId}>{job.display_name} — {jobsCopy.NEW_runHistory}</h2>
          <button
            ref={closeRef}
            type="button"
            data-clickable
            data-effect="jobs.runPanelClose"
            className="mf-ad-jobs-close"
            aria-label={jobsCopy.NEW_close}
            onClick={onClose}
          >
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M6 6l12 12M18 6 6 18" />
            </svg>
          </button>
        </div>

        {error && (
          <div role="alert" className="mf-ad-jobs-alert">
            {error}
          </div>
        )}

        {runs.map(run => (
          <div key={run.id} className="mf-ad-jobs-run-item">
            <div className="mf-ad-jobs-run-meta">
              <span>{formatStamp(run.started_at)} · {formatTook(run.took_seconds)}</span>
              <span>{run.status in jobsCopy.outcomes ? jobsCopy.outcomes[run.status as keyof typeof jobsCopy.outcomes] : run.status}</span>
            </div>
            {run.warnings.length > 0 && (
              <div className="mf-ad-jobs-note">{run.warnings.join(" · ")}</div>
            )}
            {run.log_excerpt && (
              <pre className="mf-ad-jobs-pre">{run.log_excerpt}</pre>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
