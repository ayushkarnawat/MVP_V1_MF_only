import { useId } from "react";
import type { FormEvent } from "react";
import { signInCopy as copy } from "./signInCopy";

interface EmailStepProps {
  email: string;
  submitting: boolean;
  locked: boolean;
  requestFailed?: boolean;
  onEmailChange: (value: string) => void;
  onSubmit: () => void;
}

export function EmailStep({ email, submitting, locked, requestFailed = false, onEmailChange, onSubmit }: EmailStepProps) {
  const inputId = useId();
  const canSubmit = email.trim().length > 0 && !submitting && !locked;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit) return;
    onSubmit();
  }

  return (
    <form className="ufa-signin-form" onSubmit={handleSubmit} noValidate>
      <div>
        <label htmlFor={inputId} className="ufa-signin-label">
          {copy.NEW_emailLabel}
        </label>
        <input
          id={inputId}
          type="email"
          autoComplete="email"
          className="ufa-signin-input"
          value={email}
          disabled={locked || submitting}
          onChange={(e) => onEmailChange(e.target.value)}
        />
        {requestFailed && !locked && (
          <div className="ufa-signin-hint ufa-signin-hint-error" role="alert" data-testid="mf-ad-signin-request-failed">
            {copy.NEW_requestFailed}
          </div>
        )}
        {locked && (
          <div className="ufa-signin-hint ufa-signin-hint-error" role="alert" data-testid="mf-ad-signin-hint">
            {copy.NEW_locked}
          </div>
        )}
      </div>

      <button
        type="submit"
        className="ufa-signin-btn"
        data-clickable
        data-effect="request-code"
        aria-disabled={canSubmit ? "false" : "true"}
      >
        {copy.NEW_requestCode}
      </button>
    </form>
  );
}
