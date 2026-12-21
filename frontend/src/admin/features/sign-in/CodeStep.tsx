import type { FormEvent } from "react";
import { CodeBoxes } from "./CodeBoxes";
import { signInCopy as copy } from "./signInCopy";

interface CodeStepProps {
  emailMasked: string;
  digits: string[];
  error: "wrong-code" | "locked" | "request-failed" | null;
  submitting: boolean;
  focusTrigger: number;
  onDigitsChange: (nextDigits: string[]) => void;
  onSubmit: () => void;
}

export function CodeStep({
  emailMasked,
  digits,
  error,
  submitting,
  focusTrigger,
  onDigitsChange,
  onSubmit,
}: CodeStepProps) {
  const locked = error === "locked";
  const complete = digits.length === 6 && digits.every((d) => /^\d$/.test(d));
  const canSubmit = complete && !locked && !submitting;

  function handleFormSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit) return;
    onSubmit();
  }

  return (
    <form className="ufa-signin-form" onSubmit={handleFormSubmit} noValidate>
      <div className="ufa-signin-banner" data-testid="mf-ad-signin-banner">
        <svg
          className="ufa-signin-banner-icon"
          viewBox="0 0 24 24"
          width="16"
          height="16"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="m5 12 5 5 9-10" />
        </svg>
        <span>
          {copy.NEW_codeSent} <b>{emailMasked}</b>.
        </span>
      </div>

      <div>
        <div className="ufa-signin-label">{copy.NEW_codeLabel}</div>
        <CodeBoxes
          digits={digits}
          disabled={locked || submitting}
          hasError={error !== null}
          focusTrigger={focusTrigger}
          onChange={onDigitsChange}
          onSubmit={() => {
            if (canSubmit) onSubmit();
          }}
        />
        {error === "locked" ? (
          <div className="ufa-signin-hint ufa-signin-hint-error" role="alert" data-testid="mf-ad-signin-hint">
            {copy.NEW_locked}
          </div>
        ) : error === "wrong-code" ? (
          <div className="ufa-signin-hint ufa-signin-hint-error" role="alert" data-testid="mf-ad-signin-hint">
            {copy.NEW_wrongCode}
          </div>
        ) : (
          <div className="ufa-signin-hint" data-testid="mf-ad-signin-hint">
            {copy.NEW_codeHint}
          </div>
        )}
      </div>

      <button
        type="submit"
        className="ufa-signin-btn"
        data-testid="mf-ad-signin-submit"
        data-clickable
        data-effect="verify-code"
        aria-disabled={canSubmit ? "false" : "true"}
      >
        {copy.submit}
      </button>
    </form>
  );
}
