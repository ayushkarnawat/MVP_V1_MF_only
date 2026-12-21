import { Fragment } from "react";
import type { JobRow, JobStatus } from "../../lib/adminTypes";
import { formatClock, formatTook, relativeDay } from "../../lib/istTime";
import { jobsCopy } from "./jobsCopy";

type JobAction = "run" | "log" | "warnings" | "summary";

interface JobRowWithDisplay extends JobRow {
  last_run_text?: string;
  took_text?: string;
  next_text?: string;
  warnings_text?: string;
  actions?: JobAction[];
}

interface JobsTableProps {
  rows: JobRowWithDisplay[];
  nowIso: string;
  canRun: boolean;
  onRunNow: (job: JobRow) => void;
  onOpenPanel: (job: JobRow) => void;
}

function StatusChip({ status }: { status: JobStatus }) {
  if (status === "ok") {
    return (
      <span className="mf-ad-jobs-chip k-pos" data-testid="mf-ad-jobs-status">
        <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="m5 12 5 5 9-10" />
        </svg>
        {jobsCopy.outcomes.ok}
      </span>
    );
  }
  if (status === "missed" || status === "failed") {
    return (
      <span className="mf-ad-jobs-chip k-n" data-testid="mf-ad-jobs-status">
        <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M6 6l12 12M18 6 6 18" />
        </svg>
        {status === "missed" ? jobsCopy.outcomes.missed : jobsCopy.outcomes.failed}
      </span>
    );
  }
  if (status === "attention") {
    return (
      <span className="mf-ad-jobs-chip k-w" data-testid="mf-ad-jobs-status">
        <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 3 2 20h20z" />
          <path d="M12 10v4M12 17h.01" />
        </svg>
        {jobsCopy.outcomes.attention}
      </span>
    );
  }
  return (
    <span className="mf-ad-jobs-chip k-i" data-testid="mf-ad-jobs-status">
      {status}
    </span>
  );
}

function formatDayAndTime(iso: string | null, nowIso: string): string {
  if (!iso) return "—";
  return `${relativeDay(iso, nowIso)} ${formatClock(iso)}`;
}

function rowActions(row: JobRowWithDisplay, canRun: boolean): JobAction[] {
  const base: JobAction[] = row.actions
    ? row.actions
    : [
        ...(row.warnings.length > 0 ? (["warnings"] as const) : (["log"] as const)),
        ...(row.can_run_now ? (["run"] as const) : []),
      ];
  return base.filter(action => action !== "run" || (row.can_run_now && canRun));
}

export function JobsTable({ rows, nowIso, canRun, onRunNow, onOpenPanel }: JobsTableProps) {
  return (
    <div className="mf-ad-jobs-table-card">
      <div className="mf-ad-jobs-table-scroll">
        <table className="mf-ad-jobs-table" data-testid="mf-ad-jobs-table">
          <thead>
            <tr>
              {jobsCopy.headers.map(head => (
                <th key={head} scope="col">{head}</th>
              ))}
              <th scope="col" aria-label={jobsCopy.runNow} className="mf-ad-jobs-actions" />
            </tr>
          </thead>
          <tbody>
            {rows.map(row => {
              const actions = rowActions(row, canRun);
              const lastRun = row.last_run_text ?? formatDayAndTime(row.last_run_at, nowIso);
              const took = row.took_text ?? formatTook(row.took_seconds);
              const warnings = row.warnings_text ?? (row.warnings.length ? `${row.warnings.length} · ${row.warnings.join(", ")}` : "—");
              const next = row.next_text ?? formatDayAndTime(row.next_at, nowIso);
              return (
                <tr key={row.job} data-testid="mf-ad-jobs-row" data-job={row.job}>
                  <td><b>{row.display_name}</b></td>
                  <td>{row.schedule_text}</td>
                  <td>{lastRun}</td>
                  <td>{took}</td>
                  <td><StatusChip status={row.status} /></td>
                  <td className="mf-ad-jobs-warn" title={warnings}>
                    <span className="mf-ad-jobs-warn-text">{warnings}</span>
                  </td>
                  <td>{next}</td>
                  <td className="mf-ad-jobs-actions" data-testid="mf-ad-jobs-actions">
                    {actions.map((action, index) => (
                      <Fragment key={action}>
                        {index > 0 && " · "}
                        {action === "run" && (
                          <button
                            type="button"
                            data-clickable
                            data-effect="jobs.runNow"
                            data-testid="mf-ad-jobs-run-now"
                            className="mf-ad-jobs-lnk"
                            onClick={() => onRunNow(row)}
                          >
                            {jobsCopy.runNow}
                          </button>
                        )}
                        {action === "log" && (
                          <button
                            type="button"
                            data-clickable
                            data-effect="jobs.viewLog"
                            data-testid="mf-ad-jobs-log"
                            className="mf-ad-jobs-lnk"
                            onClick={() => onOpenPanel(row)}
                          >
                            {jobsCopy.log}
                          </button>
                        )}
                        {action === "warnings" && (
                          <button
                            type="button"
                            data-clickable
                            data-effect="jobs.viewWarnings"
                            data-testid="mf-ad-jobs-warnings-link"
                            className="mf-ad-jobs-lnk"
                            onClick={() => onOpenPanel(row)}
                          >
                            {jobsCopy.seeWarnings}
                          </button>
                        )}
                        {action === "summary" && (
                          <button
                            type="button"
                            data-clickable
                            data-effect="jobs.viewSummary"
                            data-testid="mf-ad-jobs-summary"
                            className="mf-ad-jobs-lnk"
                            onClick={() => onOpenPanel(row)}
                          >
                            {jobsCopy.summary}
                          </button>
                        )}
                      </Fragment>
                    ))}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
