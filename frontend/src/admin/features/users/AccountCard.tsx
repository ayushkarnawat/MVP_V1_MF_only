import { useId, useRef, useState, type KeyboardEvent } from "react";
import { Banner } from "../../ui/Banner";
import { ReasonField } from "../../ui/ReasonField";
import { userAction, type UserAction, type UsersAccount } from "./usersApi";
import { usersCopy as copy } from "./usersCopy";
import "./usersPage.css";

export interface AccountCardProps {
  account: UsersAccount;
  canAct?: boolean;
}

interface ActionOption {
  action: UserAction;
  label: string;
  danger?: boolean;
}

export function AccountCard({ account, canAct = true }: AccountCardProps) {
  const [pending, setPending] = useState<ActionOption | null>(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const titleId = useId();
  const triggerRef = useRef<HTMLButtonElement | null>(null);

  const primaryActions: ActionOption[] = [
    { action: "resend-code", label: copy.actions[0] },
    { action: "unlock", label: copy.actions[1] },
    { action: "request-deletion", label: copy.actions[2], danger: true },
  ];

  const isInGrace = account.status.toLowerCase().includes("grace");
  const actions: ActionOption[] = isInGrace
    ? [
        ...primaryActions,
        { action: "restore-in-grace", label: copy.NEW_restore },
        { action: "reissue-undo-link", label: copy.NEW_reissue },
      ]
    : primaryActions;

  function openAction(option: ActionOption, button: HTMLButtonElement) {
    triggerRef.current = button;
    setPending(option);
    setReason("");
    setReasonError(null);
    setSubmitError(null);
  }

  function closeAction() {
    setPending(null);
    setReasonError(null);
    setSubmitError(null);
    triggerRef.current?.focus();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeAction();
    }
  }

  async function handleConfirm() {
    if (!pending) return;
    const trimmed = reason.trim();
    if (!trimmed) {
      setReasonError(copy.required);
      return;
    }
    setSubmitting(true);
    setReasonError(null);
    setSubmitError(null);
    try {
      await userAction(account.account_id, pending.action, trimmed, account.channel);
      closeAction();
    } catch {
      setSubmitError(copy.NEW_error);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="ufa-card" data-testid="mf-ad-users-account">
      <div className="ufa-u-fb">
        <div className="ufa-u-f">
          <span className="ufa-u-av">{account.initials}</span>
          <div>
            <div className="ufa-u-b6">{account.email_masked}</div>
            <div className="ufa-u-xs ufa-u-mu">{account.phone_id}</div>
          </div>
        </div>
        <span className="ufa-chip ufa-u-chip-pos">{account.status}</span>
      </div>

      <div className="ufa-u-facts">
        {account.facts.map(([label, value]) => (
          <div key={label} className="ufa-u-rw">
            <span className="ufa-u-mu ufa-u-sm">{label}</span>
            <span className="ufa-u-sm">{value}</span>
          </div>
        ))}
      </div>

      {canAct ? (
        <div className="ufa-u-actions">
          {actions.map((item) => (
            <button
              key={item.action}
              type="button"
              data-testid="mf-ad-users-action"
              data-clickable=""
              data-effect={`user-${item.action}`}
              className={`ufa-btn ufa-btn-o ufa-btn-s${item.danger ? " ufa-u-action-neg" : ""}`}
              onClick={(event) => openAction(item, event.currentTarget)}
            >
              {item.action === "resend-code" ? (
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
                  <rect x="3" y="5" width="18" height="14" rx="2" />
                  <path d="m3 7 9 6 9-6" />
                </svg>
              ) : item.action === "unlock" ? (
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
                  <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4" />
                </svg>
              ) : null}
              {item.label}
            </button>
          ))}
        </div>
      ) : null}

      {pending ? (
        <>
          <div className="ufa-u-ov" aria-hidden="true" onClick={closeAction} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="ufa-u-dlg"
            onKeyDown={handleKeyDown}
          >
            <div className="ufa-u-fb">
              <h2 id={titleId} className="ufa-h2">
                {pending.label}
              </h2>
              <button
                type="button"
                className="ufa-drawer-close"
                aria-label={copy.cancel}
                data-clickable=""
                data-effect="close-user-action"
                onClick={closeAction}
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

            <ReasonField
              value={reason}
              onChange={setReason}
              label={copy.reason}
              requiredLabel={copy.required}
              hint={copy.reasonHint}
              error={reasonError}
            />

            {submitError ? (
              <Banner tone="neg" role="alert">
                {submitError}
              </Banner>
            ) : null}

            <div className="ufa-u-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-s ufa-u-btn-grow"
                disabled={submitting}
                data-clickable=""
                data-effect="confirm-user-action"
                onClick={handleConfirm}
              >
                {copy.NEW_confirm}
              </button>
              <button
                type="button"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                data-clickable=""
                data-effect="cancel-user-action"
                onClick={closeAction}
              >
                {copy.cancel}
              </button>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
