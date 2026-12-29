import { useRef, useState } from "react";
import { ApiError } from "../../../lib/apiClient";
import { AnswerBlocks } from "../AnswerBlocks";
import { Rows } from "../blocks/Rows";
import { MIRA_COPY } from "../copy";
import { cancelJob, confirmJob, getJob, patchJob, undoJob } from "../jobsApi";
import type { Do, Job, Lang } from "../types";
import { FieldsCard } from "./FieldsCard";
import { SafePassword } from "./SafePassword";

export interface JobCardProps {
  job: Job;
  language?: Lang;
  staticMode?: boolean;
  confirmLabel?: string;
  onUpdate?: (job: Job) => void;
  onDone?: (job: Job) => void;
  onUndone?: (job: Job) => void;
  onAction?: (d: Do) => void;
}

export function JobCard({
  job,
  language = "en",
  staticMode = false,
  confirmLabel,
  onUpdate,
  onDone,
  onUndone,
  onAction,
}: JobCardProps) {
  const copy = MIRA_COPY[language];
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const confirmingRef = useRef(false);
  const connectionLostRef = useRef(false);

  const hasMissing =
    Boolean(job.needs) || job.fields.some(f => f.unsure || f.value === null);
  const canConfirm = job.status === "ready" && !hasMissing && !busy;

  const handleFieldChange = async (key: string, value: string) => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await patchJob(job.id, { fields: { [key]: value } });
      onUpdate?.(updated);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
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
          : { fields: { [job.needs?.kind ?? "choice"]: optionKey } },
      );
      onUpdate?.(updated);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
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
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setPasswordError(msg ?? copy.streamFailedText);
    } finally {
      setBusy(false);
    }
  };

  const handleConfirm = async () => {
    if (!canConfirm || confirmingRef.current) return;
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
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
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
      const msg =
        err instanceof ApiError
          ? (err.payload as { message?: string } | null)?.message
          : undefined;
      setError(msg ?? copy.streamFailedText);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="mira-aa">
        {job.steps.length > 0 && (
          <Rows style="steps" rows={job.steps} staticMode={staticMode} />
        )}
        {job.fields.length > 0 && (
          <FieldsCard
            fields={job.fields}
            language={language}
            staticMode={staticMode}
            busy={busy}
            onChange={handleFieldChange}
          />
        )}
        {job.blocks.length > 0 && (
          <AnswerBlocks
            blocks={job.blocks}
            bare
            staticMode={staticMode}
            busy={busy}
            language={language}
            onAction={d => {
              if (d.kind === "job" && d.act === "confirm") {
                void handleConfirm();
              } else if (d.kind === "job" && d.act === "undo") {
                void handleUndo();
              } else if (d.kind === "job" && d.act === "cancel") {
                void handleCancel();
              } else {
                onAction?.(d);
              }
            }}
          />
        )}
        {job.needs && job.needs.kind !== "password" && (
          <div className="mira-miss" role="status">
            <b>{job.needs.text}</b>
            {job.needs.options && job.needs.options.length > 0 && (
              <div className="mira-bt">
                {job.needs.options.map(opt => (
                  <button
                    key={opt.key}
                    type="button"
                    disabled={busy}
                    onClick={() => void handleChoice(opt.key)}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
        {error && (
          <div className="mira-miss" role="alert">
            {error}
          </div>
        )}
        {!staticMode && job.status !== "done" && job.status !== "undone" && (
          <div className="mira-foot">
            <button
              type="button"
              className="mira-pl mira-s"
              disabled={!canConfirm}
              aria-busy={busy}
              onClick={() => void handleConfirm()}
            >
              {busy ? copy.loading : (confirmLabel ?? copy.yesSave)}
            </button>
            <button
              type="button"
              className="mira-pl"
              disabled={busy}
              onClick={() => void handleCancel()}
            >
              {copy.cancel}
            </button>
          </div>
        )}
        {!staticMode && job.status === "done" && job.can_undo && (
          <div className="mira-foot">
            <button
              type="button"
              className="mira-pl"
              disabled={busy}
              onClick={() => void handleUndo()}
            >
              {copy.undo}
            </button>
          </div>
        )}
      </div>
      {!staticMode && job.needs?.kind === "password" && (
        <SafePassword
          prompt={job.needs.text}
          language={language}
          busy={busy}
          error={passwordError}
          onSubmit={handlePasswordSubmit}
          onCancel={handleCancel}
        />
      )}
    </>
  );
}
