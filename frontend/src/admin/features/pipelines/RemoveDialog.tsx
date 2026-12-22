import { type KeyboardEvent, useEffect, useId, useRef, useState } from "react";
import { u5aCopy } from "./panel/copy/U5a";
import type { Intake } from "./panel/types";
import "./intake.css";

interface RemoveDialogProps {
  intake: Intake;
  onConfirm: (reason: string) => void;
  onCancel: () => void;
}

export function RemoveDialog({ intake, onConfirm, onCancel }: RemoveDialogProps) {
  const titleId = useId();
  const reasonId = useId();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const reasonRef = useRef<HTMLInputElement>(null);
  const submittedRef = useRef(false);
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const prev = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    reasonRef.current?.focus();
    return () => {
      prev?.focus();
    };
  }, []);

  const trimmed = reason.trim();
  const canSubmit = trimmed.length > 0 && !submitting;

  function handleConfirm() {
    if (!canSubmit || submittedRef.current) return;
    submittedRef.current = true;
    setSubmitting(true);
    onConfirm(trimmed);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLDialogElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      onCancel();
      return;
    }
    if (event.key !== "Tab" || !dialogRef.current) return;
    const focusables = Array.from(
      dialogRef.current.querySelectorAll<HTMLElement>(
        "button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex='-1'])",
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

  return (
    <>
      <div className="amc-ov" aria-hidden="true" onClick={onCancel} />
      <dialog
        ref={dialogRef}
        open
        className="amc-dlg"
        aria-modal="true"
        aria-labelledby={titleId}
        onKeyDown={handleKeyDown}
      >
        <div className="amc-dlg-head">
          <div>
            <h2 id={titleId} className="amc-h2">{u5aCopy.removeTitle}</h2>
            <div className="amc-sm amc-mu amc-dlg-sub">{u5aCopy.removeSubtitle(intake)}</div>
          </div>
          <button
            type="button"
            className="amc-x"
            aria-label={u5aCopy.closeLabel}
            data-clickable=""
            data-effect="close-remove-dialog"
            onClick={onCancel}
          >
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M6 6l12 12M18 6 6 18" />
            </svg>
          </button>
        </div>

        <div className="amc-sm amc-bd">{u5aCopy.removeBody(intake.kind, intake.period)}</div>

        <div>
          <label htmlFor={reasonId} className="amc-lbl">{u5aCopy.reasonLabel}</label>
          <input
            ref={reasonRef}
            id={reasonId}
            type="text"
            className="amc-inp"
            value={reason}
            onChange={event => setReason(event.target.value)}
          />
        </div>

        <div className="amc-dlg-actions">
          <button
            type="button"
            className="amc-btn amc-btn-o"
            data-clickable=""
            data-effect="cancel-remove"
            onClick={onCancel}
          >
            {u5aCopy.cancelButton}
          </button>
          <button
            type="button"
            className="amc-btn amc-btn-danger"
            data-testid="amc-remove-confirm"
            disabled={!canSubmit}
            data-clickable=""
            data-effect="confirm-remove"
            onClick={handleConfirm}
          >
            {u5aCopy.removeButton}
          </button>
        </div>
      </dialog>
    </>
  );
}
