import { useRef, useState } from "react";
import { ApiError } from "../../../lib/apiClient";
import { MIRA_COPY } from "../copy";
import { cancelJob, confirmJob, getJob, patchJob, undoJob } from "../jobsApi";
import type { Job, Lang } from "../types";

export interface UseJobActionsOptions {
  job: Job;
  language?: Lang;
  onUpdate?: (job: Job) => void;
  onDone?: (job: Job) => void;
  onUndone?: (job: Job) => void;
}

export function useJobActions({
  job,
  language = "en",
  onUpdate,
  onDone,
  onUndone,
}: UseJobActionsOptions) {
  const copy = MIRA_COPY[language];
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const confirmingRef = useRef(false);
  const connectionLostRef = useRef(false);

  const hasMissing =
    Boolean(job.needs) || job.fields.some(f => f.unsure || f.value === null);
  const canConfirm = job.status === "ready" && !hasMissing && !busy;

  const errMsg = (err: unknown) =>
    (err instanceof ApiError
      ? (err.payload as { message?: string } | null)?.message
      : undefined) ?? copy.streamFailedText;

  /** true only when the server has the new value. */
  const handleFieldChange = async (key: string, value: string): Promise<boolean> => {
    if (busy) return false;
    setBusy(true);
    setError(null);
    try {
      const updated = await patchJob(job.id, { fields: { [key]: value } });
      onUpdate?.(updated);
      return true;
    } catch (err) {
      setError(errMsg(err));
      return false;
    } finally {
      setBusy(false);
    }
  };

  const handleChoice = async (optionKey: string) => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await patchJob(
        job.id,
        job.needs?.kind === "person"
          ? { person: optionKey, paper_id: job.needs.paper_id }
          : { fields: { [job.needs?.key ?? "choice"]: optionKey } },
      );
      onUpdate?.(updated);
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  const handlePasswordSubmit = async (password: string) => {
    if (busy) return;
    setBusy(true);
    setPasswordError(null);
    setError(null);
    try {
      const updated = await patchJob(job.id, { password });
      onUpdate?.(updated);
      if (updated.needs?.kind === "password") {
        setPasswordError(updated.needs.text);
      }
    } catch (err) {
      setPasswordError(errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async (extraBlockers = false) => {
    if (!canConfirm || extraBlockers || confirmingRef.current) return;
    confirmingRef.current = true;
    setBusy(true);
    setError(null);
    try {
      if (connectionLostRef.current) {
        const latest = await getJob(job.id);
        connectionLostRef.current = false;
        if (latest.status === "done") {
          onUpdate?.(latest);
          onDone?.(latest);
          return;
        }
        if (latest.status !== "ready") {
          onUpdate?.(latest);
          return;
        }
      }
      const updated = await confirmJob(job.id);
      onUpdate?.(updated);
      if (updated.status === "done") {
        onDone?.(updated);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        const payload = err.payload as { code?: string; message?: string } | null;
        if (payload?.code === "changed") {
          try {
            const refreshed = await getJob(job.id);
            onUpdate?.(refreshed);
          } catch {
            // keep existing preview if refresh fails
          }
          setError(copy.changedPreviewNotice);
        } else {
          setError(payload?.message ?? copy.streamFailedText);
        }
      } else {
        connectionLostRef.current = true;
        setError(copy.streamFailedText);
      }
    } finally {
      confirmingRef.current = false;
      setBusy(false);
    }
  };

  const handleUndo = async () => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await undoJob(job.id);
      onUpdate?.(updated);
      onUndone?.(updated);
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  const handleCancel = async () => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await cancelJob(job.id);
      onUpdate?.(updated);
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  return {
    busy,
    error,
    passwordError,
    hasMissing,
    canConfirm,
    handleFieldChange,
    handleChoice,
    handlePasswordSubmit,
    handleConfirm,
    handleUndo,
    handleCancel,
  };
}
