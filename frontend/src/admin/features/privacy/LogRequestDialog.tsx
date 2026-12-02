import { useId, useState, type KeyboardEvent } from "react";
import type { PrivacyKind, PrivacyRequest } from "../../lib/adminModulesTypes";
import { Banner } from "../../ui/Banner";
import { ReasonField } from "../../ui/ReasonField";
import { logPrivacyRequest } from "./privacyApi";
import { privacyCopy as copy } from "./privacyCopy";
import "./privacyPage.css";

export interface LogRequestDialogProps {
  onClose: () => void;
  onSaved: (created: PrivacyRequest) => void;
}

const KINDS: PrivacyKind[] = [
  "access",
  "correction",
  "erasure",
  "consent_withdrawal",
  "grievance",
];

export function LogRequestDialog({ onClose, onSaved }: LogRequestDialogProps) {
  const [accountId, setAccountId] = useState("");
  const [kind, setKind] = useState<PrivacyKind>("access");
  const [detail, setDetail] = useState("");
  const [receivedAt, setReceivedAt] = useState("");
  const [reason, setReason] = useState("");

  const [accountError, setAccountError] = useState<string | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [receivedError, setReceivedError] = useState<string | null>(null);
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const titleId = useId();
  const accountFieldId = useId();
  const kindFieldId = useId();
  const detailFieldId = useId();
  const receivedFieldId = useId();

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      onClose();
    }
  }

  async function handleSubmit() {
    const trimmedAccount = accountId.trim();
    const trimmedDetail = detail.trim();
    const trimmedReceived = receivedAt.trim();
    const trimmedReason = reason.trim();

    setAccountError(trimmedAccount ? null : copy.NEW_account);
    setDetailError(trimmedDetail ? null : copy.NEW_detail);
    setReceivedError(trimmedReceived ? null : copy.NEW_received);
    setReasonError(trimmedReason ? null : copy.NEW_reason);

    if (!trimmedAccount || !trimmedDetail || !trimmedReceived || !trimmedReason) {
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    try {
      const created = await logPrivacyRequest({
        account_id: trimmedAccount,
        kind,
        detail: trimmedDetail,
        received_at: trimmedReceived,
        reason: trimmedReason,
      });
      onSaved(created);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : copy.NEW_save);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <div className="ad-p-ov" aria-hidden="true" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="ad-p-dlg"
        onKeyDown={handleKeyDown}
      >
        <div className="ad-p-fb">
          <h2 id={titleId} className="ad-h2">
            {copy.log}
          </h2>
          <button
            type="button"
            className="ad-drawer-close"
            aria-label={copy.NEW_cancel}
            data-clickable=""
            data-effect="close-log-privacy-request"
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

        <div>
          <label htmlFor={accountFieldId} className="ad-lbl">
            {copy.NEW_account}
          </label>
          <input
            id={accountFieldId}
            type="text"
            className={`ad-inp ad-p-field-inp${accountError ? " is-err" : ""}`}
            aria-invalid={accountError ? true : undefined}
            value={accountId}
            onChange={(event) => setAccountId(event.target.value)}
          />
          {accountError ? (
            <div role="alert" className="ad-hint ad-hint-err">
              {accountError}
            </div>
          ) : null}
        </div>

        <div>
          <label htmlFor={kindFieldId} className="ad-lbl">
            {copy.NEW_kind}
          </label>
          <select
            id={kindFieldId}
            className="ad-inp ad-p-field-inp"
            value={kind}
            onChange={(event) => setKind(event.target.value as PrivacyKind)}
          >
            {KINDS.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor={detailFieldId} className="ad-lbl">
            {copy.NEW_detail}
          </label>
          <input
            id={detailFieldId}
            type="text"
            className={`ad-inp ad-p-field-inp${detailError ? " is-err" : ""}`}
            aria-invalid={detailError ? true : undefined}
            value={detail}
            onChange={(event) => setDetail(event.target.value)}
          />
          {detailError ? (
            <div role="alert" className="ad-hint ad-hint-err">
              {detailError}
            </div>
          ) : null}
        </div>

        <div>
          <label htmlFor={receivedFieldId} className="ad-lbl">
            {copy.NEW_received}
          </label>
          <input
            id={receivedFieldId}
            type="datetime-local"
            className={`ad-inp ad-p-field-inp${receivedError ? " is-err" : ""}`}
            aria-invalid={receivedError ? true : undefined}
            value={receivedAt}
            onChange={(event) => setReceivedAt(event.target.value)}
          />
          {receivedError ? (
            <div role="alert" className="ad-hint ad-hint-err">
              {receivedError}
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

        <div className="ad-p-dlg-actions">
          <button
            type="button"
            className="ad-btn ad-p-btn-grow"
            disabled={submitting}
            data-clickable=""
            data-effect="save-privacy-request"
            onClick={handleSubmit}
          >
            {copy.NEW_save}
          </button>
          <button
            type="button"
            className="ad-btn ad-btn-o"
            data-clickable=""
            data-effect="cancel-log-privacy-request"
            onClick={onClose}
          >
            {copy.NEW_cancel}
          </button>
        </div>
      </div>
    </>
  );
}
