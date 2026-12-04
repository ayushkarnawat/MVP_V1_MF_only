import { useState } from "react";
import { AdminLockedError } from "../../lib/adminApi";
import type { SignInState } from "./fixtures";
import { requestEmailCode, verifyEmailCode } from "./signInApi";
import { signInCopy as copy } from "./signInCopy";
import { EmailStep } from "./EmailStep";
import { CodeStep } from "./CodeStep";
import "./signInPage.css";

interface SignInPageProps {
  initialState?: SignInState;
  onSignedIn?: () => void;
}

const DEFAULT_STATE: SignInState = {
  stage: "email",
  email: "",
  emailMasked: "",
  digits: ["", "", "", "", "", ""],
  error: null,
  retryAfterSeconds: 0,
};

function maskEmail(email: string): string {
  const trimmed = email.trim();
  const atIndex = trimmed.indexOf("@");
  if (atIndex <= 0) return trimmed;
  return `${trimmed[0]}•••${trimmed.slice(atIndex)}`;
}

export function SignInPage({ initialState = DEFAULT_STATE, onSignedIn }: SignInPageProps) {
  const [stage, setStage] = useState(initialState.stage);
  const [email, setEmail] = useState(initialState.email);
  const [emailMasked, setEmailMasked] = useState(initialState.emailMasked);
  const [digits, setDigits] = useState<string[]>(initialState.digits);
  const [error, setError] = useState<"wrong-code" | "locked" | "request-failed" | null>(initialState.error);
  const [submitting, setSubmitting] = useState(false);
  const [focusTrigger, setFocusTrigger] = useState(0);

  async function handleRequestCode() {
    if (submitting || error === "locked") return;
    setSubmitting(true);
    setError(null);
    try {
      await requestEmailCode(email);
      setEmailMasked((prev) => (prev ? prev : maskEmail(email)));
      setDigits(["", "", "", "", "", ""]);
      setStage("code");
      setFocusTrigger((n) => n + 1);
    } catch (err) {
      if (err instanceof AdminLockedError) {
        setError("locked");
      } else {
        // Without this the button looked dead whenever the request failed (wrong address, server error).
        setError("request-failed");
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleVerifyCode() {
    if (submitting || error === "locked") return;
    const code = digits.join("");
    if (code.length !== 6) return;
    setSubmitting(true);
    setError(null);
    try {
      await verifyEmailCode(code);
      onSignedIn?.();
    } catch (err) {
      if (err instanceof AdminLockedError) {
        setError("locked");
      } else {
        setError("wrong-code");
        setDigits(["", "", "", "", "", ""]);
        setFocusTrigger((n) => n + 1);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="ad-signin-page">
      <div className="ad-signin-card" data-testid="mf-ad-signin-card">
        <div className="ad-signin-top">
          <span className="ad-signin-logo">
            <span className="ad-signin-logo-mark" aria-hidden="true">
              U
            </span>
            <span>{copy.logo}</span>
          </span>
          <span className="ad-signin-chip ad-signin-chip-muted">{copy.admin}</span>
          <span className="ad-signin-chip ad-signin-chip-warn" data-testid="mf-ad-signin-stage-badge">
            {copy.environment}
          </span>
        </div>

        <div>
          <h1 className="ad-signin-title">{copy.title}</h1>
          <div className="ad-signin-sub">{copy.staffOnly}</div>
        </div>

        <div className="ad-signin-stepper">
          <div
            className="ad-signin-step"
            data-testid="mf-ad-signin-step-email"
            data-state={stage === "email" ? "on" : "done"}
          >
            <i className="ad-signin-step-circle">
              {stage === "code" ? (
                <svg
                  viewBox="0 0 24 24"
                  width="12"
                  height="12"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="m5 12 5 5 9-10" />
                </svg>
              ) : (
                "1"
              )}
            </i>
            <span>{copy.NEW_emailStep}</span>
          </div>
          <span className="ad-signin-stepline" aria-hidden="true" />
          <div
            className="ad-signin-step"
            data-testid="mf-ad-signin-step-totp"
            data-state={stage === "code" ? "on" : "pending"}
          >
            <i className="ad-signin-step-circle">2</i>
            <span>{copy.emailCode}</span>
          </div>
        </div>

        {stage === "email" ? (
          <EmailStep
            email={email}
            submitting={submitting}
            locked={error === "locked"}
            requestFailed={error === "request-failed"}
            onEmailChange={setEmail}
            onSubmit={handleRequestCode}
          />
        ) : (
          <CodeStep
            emailMasked={emailMasked}
            digits={digits}
            error={error}
            submitting={submitting}
            focusTrigger={focusTrigger}
            onDigitsChange={setDigits}
            onSubmit={handleVerifyCode}
          />
        )}

        <div className="ad-signin-footnote" data-testid="mf-ad-signin-footnote">
          {copy.footnote}
        </div>
      </div>
    </main>
  );
}
