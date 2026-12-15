import { useId, useState, type KeyboardEvent } from "react";
import { Banner } from "../../ui/Banner";
import { ReasonField } from "../../ui/ReasonField";
import { eraseRequest, type PrivacyRow } from "./privacyApi";
import { privacyCopy as copy } from "./privacyCopy";
import "./privacyPage.css";

export interface EraseDialogProps {
  row: PrivacyRow;
  onClose: () => void;
  onErased: (id: string) => void;
}

export function EraseDialog({ row, onClose, onErased }: EraseDialogProps) {
  const [confirm, setConfirm] = useState("");
  const [reason, setReason] = useState("");
  const [confirmError, setConfirmError] = useState<string | null>(null);
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const titleId = useId();
  const confirmFieldId = useId();

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      onClose();
    }
  }

  async function handleSubmit() {
    const trimmedConfirm = confirm.trim();
    const trimmedReason = reason.trim();
    const labelMatches = trimmedConfirm === row.account_label;

    setConfirmError(labelMatches ? null : copy.NEW_confirmLabel);
    setReasonError(trimmedReason ? null : copy.NEW_reason);
    if (!labelMatches || !trimmedReason) return;

    setSubmitting(true);
    setSubmitError(null);
    try {
      await eraseRequest(row.id, { confirm: trimmedConfirm, reason: trimmedReason });
      onErased(row.id);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : copy.NEW_erase);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <div className="ufa-p-ov" aria-hidden="true" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="ufa-p-dlg"
        onKeyDown={handleKeyDown}
      >
        <div className="ufa-p-fb">
          <h2 id={titleId} className="ufa-h2">
            {row.account_label}
          </h2>
          <button
            type="button"
            className="ufa-drawer-close"
            aria-label={copy.NEW_cancel}
            data-clickable=""
            data-effect="close-erase-dialog"
            onClick={onClose}
          >
            <svg
              viewBox="0 0 24 24"
              width="18"
              height="18"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M6 6l12 12M18 6 6 18" />
            </svg>
          </button>
        </div>

        <div className="ufa-p-sm">
          {row.kind_label} · {row.status_label}
        </div>

        <div>
          <label htmlFor={confirmFieldId} className="ufa-lbl">
            {copy.NEW_confirmLabel}
          </label>
          <input
            id={confirmFieldId}
            type="text"
            className={`ufa-inp ufa-p-field-inp${confirmError ? " is-err" : ""}`}
            aria-invalid={confirmError ? true : undefined}
            value={confirm}
            onChange={(event) => setConfirm(event.target.value)}
          />
          {confirmError ? (
            <div role="alert" className="ufa-hint ufa-hint-err">
              {confirmError}
            </div>
          ) : null}
        </div>

        <ReasonField
          value={reason}
          onChange={setReason}
          label={copy.NEW_reason}
          hint=""
          error={reasonError}
        />

        {submitError ? (
          <Banner tone="neg" role="alert">
            {submitError}
          </Banner>
        ) : null}

        <div className="ufa-p-dlg-actions">
          <button
            type="button"
            className="ufa-btn ufa-p-btn-grow"
            disabled={submitting}
            data-clickable=""
            data-effect="submit-privacy-erase"
            onClick={handleSubmit}
          >
            {copy.NEW_erase}
          </button>
          <button
            type="button"
            className="ufa-btn ufa-btn-o"
            data-clickable=""
            data-effect="cancel-privacy-erase"
            onClick={onClose}
          >
            {copy.NEW_cancel}
          </button>
        </div>
      </div>
    </>
  );
}
