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
    <div className="ad-card" data-testid="mf-ad-users-account">
      <div className="ad-u-fb">
        <div className="ad-u-f">
          <span className="ad-u-av">{account.initials}</span>
          <div>
            <div className="ad-u-b6">{account.email_masked}</div>
            <div className="ad-u-xs ad-u-mu">{account.phone_id}</div>
          </div>
        </div>
        <span className="ad-chip ad-u-chip-pos">{account.status}</span>
      </div>

      <div className="ad-u-facts">
        {account.facts.map(([label, value]) => (
          <div key={label} className="ad-u-rw">
            <span className="ad-u-mu ad-u-sm">{label}</span>
            <span className="ad-u-sm">{value}</span>
          </div>
        ))}
      </div>

      {canAct ? (
        <div className="ad-u-actions">
          {actions.map((item) => (
            <button
              key={item.action}
              type="button"
              data-testid="mf-ad-users-action"
              data-clickable=""
              data-effect={`user-${item.action}`}
              className={`ad-btn ad-btn-o ad-btn-s${item.danger ? " ad-u-action-neg" : ""}`}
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
          <div className="ad-u-ov" aria-hidden="true" onClick={closeAction} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="ad-u-dlg"
            onKeyDown={handleKeyDown}
          >
            <div className="ad-u-fb">
              <h2 id={titleId} className="ad-h2">
                {pending.label}
              </h2>
              <button
                type="button"
                className="ad-drawer-close"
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

            <div className="ad-u-dlg-actions">
              <button
                type="button"
                className="ad-btn ad-btn-s ad-u-btn-grow"
                disabled={submitting}
                data-clickable=""
                data-effect="confirm-user-action"
                onClick={handleConfirm}
              >
                {copy.NEW_confirm}
              </button>
              <button
                type="button"
                className="ad-btn ad-btn-o ad-btn-s"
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
