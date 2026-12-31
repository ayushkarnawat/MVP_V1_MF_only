import { useState } from "react";
import { AnswerBlocks } from "../AnswerBlocks";
import { Rows } from "../blocks/Rows";
import { MIRA_COPY } from "../copy";
import type { Do, Job, Lang } from "../types";
import { openCellsForRow } from "../pictures/CheckTable";
import { FieldsCard } from "./FieldsCard";
import { SafePassword } from "./SafePassword";
import { useJobActions } from "./useJobActions";

export interface JobCardProps {
  job: Job;
  language?: Lang;
  staticMode?: boolean;
  readOnDevice?: boolean;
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
  readOnDevice = false,
  confirmLabel,
  onUpdate,
  onDone,
  onUndone,
  onAction,
}: JobCardProps) {
  const copy = MIRA_COPY[language];
  const [confirmedCells, setConfirmedCells] = useState<Record<string, string>>({});
  const {
    busy,
    error,
    passwordError,
    canConfirm,
    handleFieldChange,
    handleChoice,
    handlePasswordSubmit,
    handleConfirm,
    handleUndo,
    handleCancel,
  } = useJobActions({ job, language, onUpdate, onDone, onUndone });

  const hasUnclearCell =
    job.kind === "holdings" &&
    job.blocks.some(
      (b, bIdx) =>
        b.type === "rows" &&
        b.style === "table" &&
        b.rows.some((r, rIdx) =>
          r.warn && openCellsForRow(r).some(c => confirmedCells[`${bIdx}:${rIdx}:${c.cell}`] === undefined),
        ),
    );
  const canConfirmNow = canConfirm && !hasUnclearCell;

  return (
    <>
      <div className="mira-aa">
        {readOnDevice && <p className="mira-sm">{copy.readOnDevice}</p>}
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
            onConfirmTableCell={
              job.kind === "holdings"
                ? (bIdx, rIdx, cIdx, newValue) => {
                    const block = job.blocks[bIdx];
                    const row = block?.type === "rows" ? block.rows[rIdx] : undefined;
                    const fieldKey = row ? openCellsForRow(row).find(c => c.cell === cIdx)?.field : undefined;
                    const mark = () => setConfirmedCells(prev => ({ ...prev, [`${bIdx}:${rIdx}:${cIdx}`]: newValue }));
                    if (!fieldKey) { mark(); return true; }
                    return handleFieldChange(fieldKey, newValue).then(kept => {
                      if (kept) mark();
                      return kept;
                    });
                  }
                : undefined
            }
            onAction={d => {
              if (d.kind === "job" && d.act === "confirm") {
                void handleConfirm(hasUnclearCell);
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
        {!staticMode && job.status !== "done" && job.status !== "undone" && job.status !== "failed" && job.status !== "expired" && (
          <div className="mira-foot">
            <button
              type="button"
              className="mira-pl mira-s"
              disabled={!canConfirmNow}
              aria-busy={busy}
              onClick={() => void handleConfirm(hasUnclearCell)}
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
