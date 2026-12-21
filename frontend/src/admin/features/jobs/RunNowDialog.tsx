import { type FormEvent, type KeyboardEvent, useEffect, useId, useRef, useState } from "react";
import type { JobRow } from "../../lib/adminTypes";
import { type JobParameter, RunConflictError, runNow } from "./jobsApi";
import { jobsCopy } from "./jobsCopy";

interface RunNowDialogProps {
  job: JobRow;
  parameters?: Record<string, JobParameter>;
  onClose: () => void;
  onQueued?: (executionId: number) => void;
}

type ParamValues = Record<string, string | number | boolean>;

function initialParams(parameters: Record<string, JobParameter>): ParamValues {
  const out: ParamValues = {};
  for (const [key, schema] of Object.entries(parameters)) {
    out[key] = schema.default;
  }
  return out;
}

function areParamsValid(parameters: Record<string, JobParameter>, values: ParamValues): boolean {
  for (const [key, schema] of Object.entries(parameters)) {
    if (schema.kind === "int") {
      const num = Number(values[key]);
      if (!Number.isInteger(num) || num < schema.min || num > schema.max) return false;
    }
  }
  return true;
}

export function RunNowDialog({ job, parameters = {}, onClose, onQueued }: RunNowDialogProps) {
  const titleId = useId();
  const reasonId = useId();
  const dryRunId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);
  const reasonRef = useRef<HTMLInputElement>(null);

  const [reason, setReason] = useState("");
  const [dryRun, setDryRun] = useState(job.has_dry_run);
  const [values, setValues] = useState<ParamValues>(() => initialParams(parameters));
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const prev = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    reasonRef.current?.focus();
    return () => {
      prev?.focus();
    };
  }, []);

  const valid = reason.trim().length > 0 && areParamsValid(parameters, values);

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      onClose();
      return;
    }
    if (event.key !== "Tab" || !dialogRef.current) return;
    const focusables = Array.from(
      dialogRef.current.querySelectorAll<HTMLElement>(
        "button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex='-1'])",
      ),
    );
    if (focusables.length === 0) return;
    const index = focusables.indexOf(document.activeElement as HTMLElement);
    event.preventDefault();
    const nextIndex = event.shiftKey
      ? (index <= 0 ? focusables.length - 1 : index - 1)
      : (index === -1 || index >= focusables.length - 1 ? 0 : index + 1);
    focusables[nextIndex].focus();
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!valid || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const result = await runNow(job.job, {
        params: values,
        dryRun: job.has_dry_run ? dryRun : false,
        reason: reason.trim(),
      });
      onQueued?.(result.executionId);
      onClose();
    } catch (err) {
      if (err instanceof RunConflictError) {
        setError(jobsCopy.NEW_alreadyRunning);
      } else {
        setError(err instanceof Error ? err.message : jobsCopy.NEW_invalidParameters);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mf-ad-jobs-overlay">
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        data-testid="mf-ad-runnow-dialog"
        className="mf-ad-jobs-dlg"
        onKeyDown={handleKeyDown}
      >
        <div className="mf-ad-jobs-dlg-head">
          <h2 id={titleId}>{jobsCopy.runNow}: {job.display_name}</h2>
          <button
            type="button"
            data-clickable
            data-effect="jobs.runNowClose"
            className="mf-ad-jobs-close"
            aria-label={jobsCopy.NEW_close}
            onClick={onClose}
          >
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M6 6l12 12M18 6 6 18" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mf-ad-jobs-field" noValidate>
          <div className="mf-ad-jobs-field">
            <label htmlFor={reasonId} className="mf-ad-jobs-lbl">{jobsCopy.NEW_reason}</label>
            <input
              ref={reasonRef}
              id={reasonId}
              data-testid="mf-ad-runnow-reason"
              className="mf-ad-jobs-input"
              type="text"
              required
              value={reason}
              onChange={event => setReason(event.target.value)}
            />
          </div>

          {job.has_dry_run && (
            <label htmlFor={dryRunId} className="mf-ad-jobs-check">
              <input
                id={dryRunId}
                data-testid="mf-ad-runnow-dry"
                type="checkbox"
                checked={dryRun}
                onChange={event => setDryRun(event.target.checked)}
              />
              <span>{jobsCopy.NEW_dryRun}</span>
            </label>
          )}

          {Object.entries(parameters).map(([key, schema]) => {
            const fieldId = `${reasonId}-${key}`;
            if (schema.kind === "int") {
              return (
                <div key={key} className="mf-ad-jobs-field">
                  <label htmlFor={fieldId} className="mf-ad-jobs-lbl">{schema.label}</label>
                  <input
                    id={fieldId}
                    className="mf-ad-jobs-input"
                    type="number"
                    min={schema.min}
                    max={schema.max}
                    value={String(values[key] ?? schema.default)}
                    onChange={event => {
                      const raw = event.target.value;
                      setValues(prev => ({ ...prev, [key]: raw === "" ? Number.NaN : Number(raw) }));
                    }}
                  />
                </div>
              );
            }
            if (schema.kind === "bool") {
              return (
                <label key={key} htmlFor={fieldId} className="mf-ad-jobs-check">
                  <input
                    id={fieldId}
                    type="checkbox"
                    checked={Boolean(values[key])}
                    onChange={event => setValues(prev => ({ ...prev, [key]: event.target.checked }))}
                  />
                  <span>{schema.label}</span>
                </label>
              );
            }
            return (
              <div key={key} className="mf-ad-jobs-field">
                <label htmlFor={fieldId} className="mf-ad-jobs-lbl">{schema.label}</label>
                <select
                  id={fieldId}
                  className="mf-ad-jobs-select"
                  value={String(values[key] ?? schema.default)}
                  onChange={event => setValues(prev => ({ ...prev, [key]: event.target.value }))}
                >
                  {schema.choices.map(choice => (
                    <option key={choice.value} value={choice.value}>{choice.label}</option>
                  ))}
                </select>
              </div>
            );
          })}

          {error && (
            <div role="alert" className="mf-ad-jobs-alert">
              {error}
            </div>
          )}

          <div className="mf-ad-jobs-dlg-actions">
            <button
              type="button"
              data-clickable
              data-effect="jobs.runNowCancel"
              className="mf-ad-jobs-btn mf-ad-jobs-btn-o mf-ad-jobs-btn-s"
              onClick={onClose}
            >
              {jobsCopy.NEW_cancel}
            </button>
            <button
              type="submit"
              data-clickable
              data-effect="jobs.runNowSubmit"
              data-testid="mf-ad-runnow-submit"
              className="mf-ad-jobs-btn mf-ad-jobs-btn-s"
              aria-disabled={!valid || submitting ? "true" : "false"}
            >
              {jobsCopy.runNow}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
