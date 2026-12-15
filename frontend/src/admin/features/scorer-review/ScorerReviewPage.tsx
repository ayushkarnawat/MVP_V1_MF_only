import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { Chip, type ChipTone } from "../../components/Chip";
import { Banner } from "../../ui/Banner";
import { scorerReviewTestIds, type ScorerReviewPageProps } from "./ScorerReviewPage.props";
import { fetchHeld, keepHeld, publishHeld } from "./scorerReviewApi";
import { scorerReviewCopy as copy } from "./scorerReviewCopy";
import { bodyFor, selectionState } from "./scorerReviewLogic";
import type { HeldPayload, ReviewAction } from "./types";
import "../../ui/adminUi.css";
import "./scorerReviewPage.css";

function bandTone(band: string): ChipTone {
  switch (band) {
    case "Excellent":
    case "Good":
      return "pos";
    case "Below Average":
      return "warn";
    case "Weak":
      return "neg";
    default:
      return "muted";
  }
}

export function ScorerReviewPage({ initialData, me }: ScorerReviewPageProps) {
  const [data, setData] = useState<HeldPayload | null>(initialData ?? null);
  const [selectedIds, setSelectedIds] = useState<string[]>(() =>
    initialData ? selectionState(initialData.rows).selected : [],
  );
  const [dialogAction, setDialogAction] = useState<ReviewAction | null>(null);
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const titleId = useId();
  const reasonId = useId();
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const reasonRef = useRef<HTMLTextAreaElement | null>(null);

  const canReview = Boolean(me?.permissions.includes("scorer.review"));

  useEffect(() => {
    if (initialData) {
      setData(initialData);
      setSelectedIds(selectionState(initialData.rows).selected);
      return;
    }
    let active = true;
    fetchHeld()
      .then((payload) => {
        if (!active) return;
        setData(payload);
        setSelectedIds(selectionState(payload.rows).selected);
      })
      .catch(() => {
        if (active) setLoadError(copy.NEW_error);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  useEffect(() => {
    if (dialogAction) {
      reasonRef.current?.focus();
    }
  }, [dialogAction]);

  const rows = data?.rows ?? [];
  const selection = selectionState(rows, selectedIds);
  const selectedSet = new Set(selection.selected);

  function toggleRow(schemeId: string) {
    setSelectedIds((prev) => selectionState(rows, prev, schemeId).selected);
  }

  function openDialog(action: ReviewAction, button: HTMLButtonElement) {
    triggerRef.current = button;
    setDialogAction(action);
    setReason("");
    setSubmitError(null);
  }

  function closeDialog() {
    setDialogAction(null);
    setSubmitError(null);
    triggerRef.current?.focus();
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeDialog();
    }
  }

  async function handleConfirm() {
    if (!dialogAction || !data || !reason.trim() || submitting) return;
    setSubmitting(true);
    setSubmitError(null);
    const body = bodyFor(dialogAction, rows, selection.selected, data.as_of, reason);
    try {
      if (dialogAction === "publish") {
        await publishHeld(body);
      } else {
        await keepHeld(body);
      }
      const refreshed = await fetchHeld();
      setData(refreshed);
      setSelectedIds(selectionState(refreshed.rows).selected);
      setStatusMessage(copy.NEW_saved);
      closeDialog();
    } catch {
      setSubmitError(copy.NEW_error);
    } finally {
      setSubmitting(false);
    }
  }

  const isEmpty = data !== null && rows.length === 0;
  const dialogCount = selection.selected.length;
  const dialogTitle =
    dialogAction === "publish" ? copy.publishTitle(dialogCount) : copy.keepTitle(dialogCount);
  const dialogBody = dialogAction === "publish" ? copy.publishBody : copy.keepBody;
  const confirmLabel = dialogAction === "publish" ? copy.publish : copy.keep;

  return (
    <div data-testid={scorerReviewTestIds.page}>
      <div className="ufa-sr-ph">
        <h1 className="ufa-sr-h1">{copy.title}</h1>
        {!isEmpty ? <p className="ufa-sr-sub">{copy.subtitle}</p> : null}
      </div>

      {statusMessage ? (
        <div className="ufa-sr-status">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      {loadError ? (
        <div className="ufa-sr-status">
          <Banner tone="neg" role="alert" testId={scorerReviewTestIds.error}>
            {loadError}
          </Banner>
        </div>
      ) : null}

      {isEmpty ? (
        <div className="ufa-card" data-testid={scorerReviewTestIds.empty}>
          <p className="ufa-sr-empty">{copy.empty}</p>
        </div>
      ) : data !== null ? (
        <div className="ufa-card">
          <div className="ufa-sr-card-head">
            <h2 className="ufa-sr-card-title" data-testid={scorerReviewTestIds.count}>
              {copy.count(rows.length)}
            </h2>
            {data.as_of ? <span className="ufa-sr-asof">{copy.asOf(data.as_of)}</span> : null}
          </div>

          <div className="ufa-table-scroll">
            <table className="ufa-table" data-testid={scorerReviewTestIds.table}>
              <thead>
                <tr>
                  <th scope="col" />
                  {copy.headers.map((header) => (
                    <th key={header} scope="col">
                      {header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.scheme_id} data-testid={scorerReviewTestIds.row(row.scheme_id)}>
                    <td>
                      <input
                        type="checkbox"
                        className="ufa-sr-cb"
                        aria-label={row.fund_name}
                        checked={selectedSet.has(row.scheme_id)}
                        data-testid={scorerReviewTestIds.select(row.scheme_id)}
                        onChange={() => toggleRow(row.scheme_id)}
                      />
                    </td>
                    <td className="ufa-sr-fund">{row.fund_name}</td>
                    <td>{row.plan}</td>
                    <td>
                      <span className="ufa-sr-score-cell">
                        {row.old_band ? <Chip tone={bandTone(row.old_band)}>{row.old_band}</Chip> : null}
                        {row.old_score !== null ? <span>{row.old_score}</span> : null}
                      </span>
                    </td>
                    <td>
                      <span className="ufa-sr-score-cell">
                        <Chip tone={bandTone(row.new_band)}>{row.new_band}</Chip>
                        <span>{row.new_score}</span>
                      </span>
                    </td>
                    <td>{row.move}</td>
                    <td>{row.why}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {canReview ? (
            <div className="ufa-sr-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                disabled={selection.disabled}
                data-clickable="" data-effect="open"
                data-testid={scorerReviewTestIds.keep}
                onClick={(event) => openDialog("keep", event.currentTarget)}
              >
                {copy.keepOld}
              </button>
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
                disabled={selection.disabled}
                data-clickable="" data-effect="open"
                data-testid={scorerReviewTestIds.publish}
                onClick={(event) => openDialog("publish", event.currentTarget)}
              >
                {copy.publishSelected}
              </button>
            </div>
          ) : null}
        </div>
      ) : null}

      {dialogAction ? (
        <>
          <div className="ufa-sr-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="ufa-sr-dlg"
            data-testid={scorerReviewTestIds.dialog}
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={titleId} className="ufa-h2">
              {dialogTitle}
            </h2>
            <p className="ufa-sr-dlg-body">{dialogBody}</p>

            <div>
              <div className="ufa-lbl">
                <label htmlFor={reasonId}>{copy.reason}</label>
              </div>
              <textarea
                ref={reasonRef}
                id={reasonId}
                required
                className="ufa-inp ufa-reason-ta"
                data-testid={scorerReviewTestIds.reason}
                value={reason}
                onChange={(event) => setReason(event.target.value)}
              />
            </div>

            {submitError ? (
              <Banner tone="neg" role="alert" testId={scorerReviewTestIds.error}>
                {submitError}
              </Banner>
            ) : null}

            <div className="ufa-sr-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                data-clickable="" data-effect="close"
                data-testid={scorerReviewTestIds.cancel}
                onClick={closeDialog}
              >
                {copy.cancel}
              </button>
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
                disabled={!reason.trim() || submitting}
                data-clickable="" data-effect="save"
                data-testid={scorerReviewTestIds.confirm}
                onClick={handleConfirm}
              >
                {confirmLabel}
              </button>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
