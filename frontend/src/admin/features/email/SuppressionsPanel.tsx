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
    <form className="ufa-em-form" onSubmit={handleSubmit}>
      <div>
        <label htmlFor={emailId} className="ufa-lbl">
          <span>{copy.NEW_email}</span>
        </label>
        <input
          id={emailId}
          type="email"
          required
          className="ufa-inp ufa-em-input"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
      </div>

      <div>
        <div className="ufa-lbl">
          <label htmlFor={reasonId}>{copy.NEW_reason}</label>
          <span className="ufa-chip ufa-chip-neg ufa-req-chip">Required</span>
        </div>
        <textarea
          id={reasonId}
          required
          className="ufa-inp ufa-reason-ta"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </div>

      {error ? (
        <Banner tone="neg" role="alert">
          {error}
        </Banner>
      ) : null}

      <div className="ufa-em-form-actions">
        {onCancel ? (
          <button
            type="button"
            className="ufa-btn ufa-btn-o ufa-btn-s"
            data-clickable=""
            data-effect="cancel-suppression"
            onClick={onCancel}
          >
            {copy.NEW_cancel}
          </button>
        ) : null}
        <button
          type="submit"
          className="ufa-btn ufa-btn-s"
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
