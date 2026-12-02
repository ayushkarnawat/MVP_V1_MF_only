import { useId, useState, type FormEvent } from "react";
import { Banner } from "../../ui/Banner";
import { suppressEmail } from "./emailApi";
import { emailCopy as copy } from "./emailCopy";
import "./emailPage.css";

export interface SuppressionsPanelProps {
  initialEmail?: string;
  onSaved?: (email: string) => void;
  onCancel?: () => void;
}

export function SuppressionsPanel({ initialEmail = "", onSaved, onCancel }: SuppressionsPanelProps) {
  const [email, setEmail] = useState(initialEmail);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const emailId = useId();
  const reasonId = useId();

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmedEmail = email.trim();
    const trimmedReason = reason.trim();
    if (!trimmedEmail || !trimmedReason) {
      setError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await suppressEmail(trimmedEmail, trimmedReason);
      onSaved?.(trimmedEmail);
    } catch (err) {
      setError(err instanceof Error ? err.message : copy.NEW_reason);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="ad-em-form" onSubmit={handleSubmit}>
      <div>
        <label htmlFor={emailId} className="ad-lbl">
          <span>{copy.NEW_email}</span>
        </label>
        <input
          id={emailId}
          type="email"
          required
          className="ad-inp ad-em-input"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
      </div>

      <div>
        <div className="ad-lbl">
          <label htmlFor={reasonId}>{copy.NEW_reason}</label>
          <span className="ad-chip ad-chip-neg ad-req-chip">Required</span>
        </div>
        <textarea
          id={reasonId}
          required
          className="ad-inp ad-reason-ta"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </div>

      {error ? (
        <Banner tone="neg" role="alert">
          {error}
        </Banner>
      ) : null}

      <div className="ad-em-form-actions">
        {onCancel ? (
          <button
            type="button"
            className="ad-btn ad-btn-o ad-btn-s"
            data-clickable=""
            data-effect="cancel-suppression"
            onClick={onCancel}
          >
            {copy.NEW_cancel}
          </button>
        ) : null}
        <button
          type="submit"
          className="ad-btn ad-btn-s"
          disabled={submitting}
          data-clickable=""
          data-effect="submit-suppression"
        >
          {copy.NEW_suppress}
        </button>
      </div>
    </form>
  );
}
