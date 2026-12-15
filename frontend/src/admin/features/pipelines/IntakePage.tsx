import { useEffect, useId, useRef, useState, type ChangeEvent, type KeyboardEvent } from "react";
import { useNavigate } from "react-router";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { Segmented } from "../../ui/Segmented";
import { DryRunPanel } from "./DryRunPanel";
import {
  chooseIntake,
  commitIntake,
  fetchIntake,
  rejectIntake,
  undoIntake,
  uploadIntake,
  type IntakePreview,
} from "./pipelinesApi";
import { pipelinesCopy as copy } from "./pipelinesCopy";
import "./pipelinesPage.css";

export interface IntakePageProps {
  initialData?: IntakePreview;
  me?: AdminMe;
  nowIso?: string;
}

const SEG_KEYS = ["due", "intake", "jobs", "coverage"] as const;
type SegmentKey = (typeof SEG_KEYS)[number];
type DialogKind = "commit" | "undo" | "reject" | "choose" | null;

const ALLOWED_EXTENSIONS = /\.(pdf|xls|xlsx|zip)$/i;
const MAX_UPLOAD_BYTES = 25 * 1024 * 1024;
const THIRTY_DAYS_MS = 30 * 24 * 60 * 60 * 1000;

function fileStatusChipClass(statusLabel: string): string {
  if (statusLabel === copy.dryRunOk) return "ufa-chip ufa-chip-pos";
  if (statusLabel === copy.needsChoice) return "ufa-chip ufa-chip-warn";
  return "ufa-chip ufa-chip-info";
}

function isUndoExpired(committedAt: string | null, nowIso?: string): boolean {
  if (!committedAt) return false;
  const committedMs = Date.parse(committedAt);
  const nowMs = nowIso ? Date.parse(nowIso) : Date.now();
  if (Number.isNaN(committedMs) || Number.isNaN(nowMs)) return false;
  return nowMs - committedMs > THIRTY_DAYS_MS;
}

export function IntakePage({ initialData, me, nowIso }: IntakePageProps) {
  const navigate = useNavigate();
  const [data, setData] = useState<IntakePreview | null>(initialData ?? null);
  const [segment, setSegment] = useState<SegmentKey>("intake");
  const [dialog, setDialog] = useState<DialogKind>(null);
  const [reason, setReason] = useState("");
  const [house, setHouse] = useState(initialData?.fund_house ?? "");
  const [period, setPeriod] = useState(initialData?.period ?? "");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const titleId = useId();
  const reasonId = useId();
  const houseId = useId();
  const periodId = useId();

  const canRun = Boolean(me?.permissions.includes("pipelines.run"));

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchIntake("current")
      .then((res) => {
        if (!active) return;
        setData(res);
        setHouse(res.fund_house);
        setPeriod(res.period);
      })
      .catch(() => {
        if (active) setError(copy.NEW_notAvailable);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  function handleSegmentChange(next: SegmentKey) {
    setSegment(next);
    if (next === "due") {
      navigate("/admin/pipelines");
    }
  }

  function openDialog(kind: Exclude<DialogKind, null>, button?: HTMLButtonElement) {
    triggerRef.current = button ?? null;
    setDialog(kind);
    setReason("");
    setReasonError(null);
    setError(null);
    if (data) {
      setHouse(data.fund_house);
      setPeriod(data.period);
    }
  }

  function closeDialog() {
    setDialog(null);
    setReasonError(null);
    triggerRef.current?.focus();
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeDialog();
    }
  }

  async function handleSelectFile(id: string) {
    try {
      const next = await fetchIntake(id);
      setData(next);
      setHouse(next.fund_house);
      setPeriod(next.period);
    } catch {
      setError(copy.NEW_notAvailable);
    }
  }

  async function handleFilesSelected(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? []);
    event.target.value = "";
    if (files.length === 0) return;
    const invalid = files.some(
      (file) => !ALLOWED_EXTENSIONS.test(file.name) || file.size > MAX_UPLOAD_BYTES
    );
    if (invalid) {
      setError(copy.NEW_uploadError);
      return;
    }
    setError(null);
    try {
      await uploadIntake(files);
    } catch {
      setError(copy.NEW_uploadError);
    }
  }

  async function handleDialogConfirm() {
    if (!data || !dialog) return;
    const trimmed = reason.trim();
    if (!trimmed) {
      setReasonError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setReasonError(null);
    setError(null);
    try {
      if (dialog === "commit") {
        const updated = await commitIntake(data.id, trimmed);
        setData(updated);
      } else if (dialog === "undo") {
        const updated = await undoIntake(data.id, trimmed);
        setData(updated);
      } else if (dialog === "reject") {
        await rejectIntake(data.id, trimmed);
      } else if (dialog === "choose") {
        const updated = await chooseIntake(data.id, {
          fund_house: house.trim(),
          period: period.trim(),
          reason: trimmed,
        });
        setData(updated);
      }
      closeDialog();
    } catch (err) {
      if (err instanceof Error && err.message.includes("(409)")) {
        setError(copy.NEW_undoClosed);
      } else {
        setError(copy.NEW_notAvailable);
      }
    } finally {
      setSubmitting(false);
    }
  }

  const canCommit = data?.status === "dry_run_ok";
  const isCommitted = data?.status === "committed";
  const undoExpired = isUndoExpired(data?.committed_at ?? null, nowIso);

  const dialogTitle =
    dialog === "commit"
      ? copy.commit
      : dialog === "undo"
        ? copy.NEW_undoTitle
        : dialog === "reject"
          ? copy.rejectFile
          : copy.NEW_chooseTitle;

  return (
    <div>
      <div className="ufa-pl-ph">
        <div>
          <h1 className="ufa-pl-h1">{copy.title}</h1>
          <div className="ufa-pl-sub">{copy.intakeSubtitle}</div>
        </div>
        {canRun ? (
          <div className="ufa-pl-actions">
            <button
              type="button"
              className="ufa-btn ufa-btn-o ufa-btn-s"
              data-clickable=""
              data-effect="open-reject-intake"
              onClick={(event) => openDialog("reject", event.currentTarget)}
            >
              <svg
                viewBox="0 0 24 24"
                width="14"
                height="14"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M6 6l12 12M18 6 6 18" />
              </svg>
              {copy.rejectFile}
            </button>
            {isCommitted ? (
              <button
                type="button"
                className={`ufa-btn ufa-btn-o ufa-btn-s${undoExpired ? " ufa-btn-off" : ""}`}
                data-testid="mf-ad-pipelines-undo"
                aria-disabled={undoExpired ? "true" : undefined}
                data-clickable=""
                data-effect="open-undo-intake"
                onClick={(event) => {
                  if (!undoExpired) openDialog("undo", event.currentTarget);
                }}
              >
                {copy.undo}
              </button>
            ) : (
              <button
                type="button"
                className={`ufa-btn ufa-btn-s${canCommit ? "" : " ufa-btn-off"}`}
                data-testid="mf-ad-pipelines-commit"
                aria-disabled={canCommit ? undefined : "true"}
                data-clickable=""
                data-effect="open-commit-intake"
                onClick={(event) => {
                  if (canCommit) openDialog("commit", event.currentTarget);
                }}
              >
                <svg
                  viewBox="0 0 24 24"
                  width="14"
                  height="14"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="m5 12 5 5 9-10" />
                </svg>
                {copy.commit}
              </button>
            )}
          </div>
        ) : null}
      </div>

      <Segmented
        testId="mf-ad-pipelines-seg"
        value={segment}
        onChange={handleSegmentChange}
        items={copy.intakeSegments.map((label, index) => ({
          value: SEG_KEYS[index],
          label,
        }))}
      />

      {error ? (
        <div className="ufa-pl-ban-wrap">
          <Banner tone="neg" role="alert">
            {error}
          </Banner>
        </div>
      ) : null}

      {data ? (
        <div className="ufa-pl-grid">
          <div className="ufa-pl-left">
            {canRun ? (
              <div
                className="ufa-card ufa-pl-drop"
                data-testid="mf-ad-pipelines-drop"
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  multiple
                  accept=".pdf,.xls,.xlsx,.zip"
                  className="ufa-pl-hidden-input"
                  onChange={handleFilesSelected}
                />
                <button
                  type="button"
                  className="ufa-pl-file-btn"
                  data-clickable=""
                  data-effect="upload-intake-files"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <div className="ufa-pl-drop-title">{copy.dropMore}</div>
                  <div className="ufa-pl-drop-hint">{copy.fileHint}</div>
                </button>
              </div>
            ) : null}

            {data.files.map((file) => {
              const selected = file.id === data.id;
              return (
                <div
                  key={file.id}
                  data-testid="mf-ad-pipelines-intake-file"
                  className={`ufa-card ufa-pl-file${selected ? " is-selected" : ""}`}
                >
                  <button
                    type="button"
                    className="ufa-pl-file-btn"
                    data-clickable=""
                    data-effect="select-intake-file"
                    onClick={() => handleSelectFile(file.id)}
                  >
                    <div className="ufa-pl-file-row">
                      <span className="ufa-pl-file-name">{file.name}</span>
                    </div>
                    <div className="ufa-pl-file-meta">
                      <span className="ufa-pl-file-sub">{file.label}</span>
                      <span className={fileStatusChipClass(file.status_label)}>
                        {file.status_label}
                      </span>
                    </div>
                  </button>
                </div>
              );
            })}
          </div>

          <DryRunPanel
            data={data}
            canRun={canRun}
            onOpenChoose={() => openDialog("choose")}
          />
        </div>
      ) : null}

      {dialog ? (
        <>
          <div className="ufa-pl-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="ufa-pl-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={titleId} className="ufa-h2">
              {dialogTitle}
            </h2>

            {dialog === "choose" ? (
              <>
                <div>
                  <label htmlFor={houseId} className="ufa-lbl">
                    {copy.NEW_house}
                  </label>
                  <input
                    id={houseId}
                    type="text"
                    className="ufa-inp ufa-pl-field-inp"
                    value={house}
                    onChange={(event) => setHouse(event.target.value)}
                  />
                </div>
                <div>
                  <label htmlFor={periodId} className="ufa-lbl">
                    {copy.NEW_period}
                  </label>
                  <input
                    id={periodId}
                    type="text"
                    className="ufa-inp ufa-pl-field-inp"
                    value={period}
                    onChange={(event) => setPeriod(event.target.value)}
                  />
                </div>
              </>
            ) : null}

            <div>
              <div className="ufa-lbl">
                <label htmlFor={reasonId}>{copy.NEW_reason}</label>
              </div>
              <textarea
                id={reasonId}
                required
                aria-invalid={reasonError ? true : undefined}
                className={`ufa-inp ufa-reason-ta${reasonError ? " is-err" : ""}`}
                value={reason}
                onChange={(event) => setReason(event.target.value)}
              />
              {reasonError ? (
                <div role="alert" className="ufa-hint ufa-hint-err">
                  {reasonError}
                </div>
              ) : null}
            </div>

            <div className="ufa-pl-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                data-clickable=""
                data-effect="cancel-intake-dialog"
                onClick={closeDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
                disabled={submitting}
                data-clickable=""
                data-effect="confirm-intake-dialog"
                onClick={handleDialogConfirm}
              >
                {copy.NEW_confirm}
              </button>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
