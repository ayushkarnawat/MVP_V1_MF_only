import { useEffect, useState } from "react";
import { ApiError } from "../../../lib/apiClient";
import { MIRA_COPY } from "../copy";
import { listJobs, undoJob } from "../jobsApi";
import type { Job, Lang } from "../types";

export interface ActivityProps {
  language?: Lang;
  jobs?: Job[];
  staticMode?: boolean;
  onOpenJob?: (job: Job) => void;
  onUndone?: (job: Job) => void;
}

export function Activity({
  language = "en",
  jobs: suppliedJobs,
  staticMode = false,
  onOpenJob,
  onUndone,
}: ActivityProps) {
  const copy = MIRA_COPY[language];
  const [jobs, setJobs] = useState<Job[]>(suppliedJobs ?? []);
  const [loading, setLoading] = useState(!suppliedJobs && !staticMode);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (suppliedJobs) {
      setJobs(suppliedJobs);
      return;
    }
    if (staticMode) return;
    const controller = new AbortController();
    setLoading(true);
    listJobs(controller.signal)
      .then(list => {
        setJobs(list);
        setLoading(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        const msg =
          err instanceof ApiError
            ? (err.payload as { message?: string } | null)?.message
            : undefined;
        setError(msg ?? copy.streamFailedText);
        setLoading(false);
      });
    return () => controller.abort();
  }, [suppliedJobs, staticMode, copy.streamFailedText]);

  const handleUndo = async (id: string) => {
    if (busyId) return;
    setBusyId(id);
    setError(null);
    try {
      const updated = await undoJob(id);
      setJobs(prev => prev.map(j => (j.id === id ? updated : j)));
      onUndone?.(updated);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <>
      <div className="mira-hi">{copy.activityTitle}</div>
      {loading && <p className="mira-sm">{copy.loading}</p>}
      {error && (
        <div className="mira-miss" role="alert">
          {error}
        </div>
      )}
      {jobs.map(job => {
        const isPending = job.status === "needs" || job.status === "ready";
        const isDone = job.status === "done";
        const markClass = isPending
          ? "mira-ck mira-q"
          : isDone
            ? "mira-ck"
            : "mira-ck mira-nn";
        const markSymbol = isPending ? "?" : isDone ? "✓" : "–";
        const subText = job.toast ?? (job.person ? job.person : "");
        return (
          <div key={job.id} className="mira-cl">
            <span className={markClass}>{markSymbol}</span>
            <div>
              <b>{job.title}</b>
              {subText && <p>{subText}</p>}
            </div>
            {(isPending || (isDone && job.can_undo)) && (
              <>
                <span className="mira-g" style={{ flex: 1 }}></span>
                <button
                  className="mira-pl"
                  type="button"
                  style={{ alignSelf: "center" }}
                  disabled={busyId === job.id}
                  onClick={() => {
                    if (isPending) onOpenJob?.(job);
                    else void handleUndo(job.id);
                  }}
                >
                  {isPending ? copy.activityLook : copy.undo}
                </button>
              </>
            )}
          </div>
        );
      })}
      <div className="mira-foot">
        <span className="mira-chk">{copy.activityFoot}</span>
      </div>
    </>
  );
}
