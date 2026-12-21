import { useEffect, useRef, useState } from "react";
import type { AdminMe, JobRow, JobsResponse } from "../../lib/adminTypes";
import { can } from "../../lib/permissions";
import { DriftBanner } from "./DriftBanner";
import { fetchJobs } from "./jobsApi";
import { jobsCopy } from "./jobsCopy";
import { JobsSummary } from "./JobsSummary";
import { JobsTable } from "./JobsTable";
import { RunNowDialog } from "./RunNowDialog";
import { RunPanel } from "./RunPanel";
import "./jobsPage.css";

interface JobsPageProps {
  initialData?: JobsResponse;
  me?: AdminMe;
  nowIso?: string;
}

export function JobsPage({ initialData, me, nowIso }: JobsPageProps) {
  const [data, setData] = useState<JobsResponse | undefined>(initialData);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [runNowJob, setRunNowJob] = useState<JobRow | null>(null);
  const [panelJob, setPanelJob] = useState<JobRow | null>(null);
  const pageRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (initialData) return;
    let cancelled = false;
    fetchJobs()
      .then(result => {
        if (!cancelled) setData(result);
      })
      .catch(err => {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      cancelled = true;
    };
  }, [initialData]);

  async function handleRefresh() {
    const active = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const activeRow = active?.closest("[data-job]")?.getAttribute("data-job") ?? null;
    const activeTestId = active?.getAttribute("data-testid") ?? null;
    setRefreshing(true);
    setError(null);
    try {
      const next = await fetchJobs();
      setData(next);
      if (activeRow && activeTestId) {
        queueMicrotask(() => {
          const target = pageRef.current?.querySelector<HTMLElement>(
            `[data-job="${activeRow}"] [data-testid="${activeTestId}"]`,
          );
          target?.focus();
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setRefreshing(false);
    }
  }

  const effectiveNow = nowIso ?? new Date().toISOString();
  const canRun = me ? can(me, "jobs.run") : false;

  return (
    <div ref={pageRef}>
      <div className="mf-ad-jobs-ph">
        <div>
          <h1>{jobsCopy.title}</h1>
          <div className="mf-ad-jobs-sub">{jobsCopy.subtitle}</div>
        </div>
        <div>
          <button
            type="button"
            data-clickable
            data-effect="jobs.refresh"
            className="mf-ad-jobs-btn mf-ad-jobs-btn-o mf-ad-jobs-btn-s"
            disabled={refreshing}
            onClick={handleRefresh}
          >
            <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4" />
            </svg>
            {jobsCopy.refresh}
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="mf-ad-jobs-alert">
          {error}
        </div>
      )}

      {data && (
        <>
          <JobsSummary summary={data.summary} rows={data.rows} />
          <JobsTable
            rows={data.rows}
            nowIso={effectiveNow}
            canRun={canRun}
            onRunNow={setRunNowJob}
            onOpenPanel={setPanelJob}
          />
          <DriftBanner drift={data.drift} />
        </>
      )}

      {runNowJob && (
        <RunNowDialog
          job={runNowJob}
          onClose={() => setRunNowJob(null)}
          onQueued={() => {
            void handleRefresh();
          }}
        />
      )}

      {panelJob && (
        <RunPanel job={panelJob} onClose={() => setPanelJob(null)} />
      )}
    </div>
  );
}
