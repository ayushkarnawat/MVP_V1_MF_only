import { type FormEvent, useEffect, useRef, useState } from "react";
import type { AdminRole } from "../../lib/adminTypes";
import { adminsCopy as copy } from "./adminsCopy";
import { roleLabel } from "./AdminsTable";

interface InviteDialogProps {
  onClose: () => void;
  onSubmit: (body: {
    name: string;
    email: string;
    role: AdminRole;
    reason: string;
  }) => Promise<void>;
}

const ROLES: AdminRole[] = ["owner", "ops", "support", "reviewer"];

export function InviteDialog({ onClose, onSubmit }: InviteDialogProps) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<AdminRole>("ops");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const nameRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const previousFocus = document.activeElement as HTMLElement | null;
    nameRef.current?.focus();

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && !submitting) {
        onClose();
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      previousFocus?.focus?.();
    };
  }, [onClose, submitting]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmedReason = reason.trim();
    if (!trimmedReason) {
      setError(copy.NEW_reasonRequired);
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        name: name.trim(),
        email: email.trim(),
        role,
        reason: trimmedReason,
      });
    } catch {
      setError(copy.NEW_changeFailed);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="ufa-admins-overlay">
      <div
        className="ufa-admins-backdrop"
        aria-hidden="true"
        onClick={() => {
          if (!submitting) onClose();
        }}
      />
      <div
        className="ufa-admins-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ufa-admins-invite-title"
      >
        <div className="ufa-admins-dialog-head">
          <h2 id="ufa-admins-invite-title" className="ufa-admins-dialog-title">
            {copy.NEW_inviteAdmin}
          </h2>
        </div>

        <div className="ufa-admins-notice">{copy.NEW_ownerEmailNotice}</div>

        <form className="ufa-admins-form" noValidate onSubmit={handleSubmit}>
          <div className="ufa-admins-field">
            <label className="ufa-admins-label" htmlFor="ufa-admins-invite-name">
              {copy.NEW_name}
            </label>
            <input
              ref={nameRef}
              id="ufa-admins-invite-name"
              type="text"
              className="ufa-admins-input"
              required
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </div>

          <div className="ufa-admins-field">
            <label className="ufa-admins-label" htmlFor="ufa-admins-invite-email">
              {copy.NEW_email}
            </label>
            <input
              id="ufa-admins-invite-email"
              type="email"
              className="ufa-admins-input"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </div>

          <div className="ufa-admins-field">
            <label className="ufa-admins-label" htmlFor="ufa-admins-invite-role">
              {copy.NEW_role}
            </label>
            <select
              id="ufa-admins-invite-role"
              className="ufa-admins-select"
              value={role}
              onChange={(event) => setRole(event.target.value as AdminRole)}
            >
              {ROLES.map((item) => (
                <option key={item} value={item}>
                  {roleLabel(item)}
                </option>
              ))}
            </select>
          </div>

          <div className="ufa-admins-field">
            <label
              className="ufa-admins-label"
              htmlFor="ufa-admins-invite-reason"
            >
              {copy.NEW_reason}
            </label>
            <textarea
              id="ufa-admins-invite-reason"
              className="ufa-admins-textarea"
              data-testid="mf-ad-admins-reason"
              required
              value={reason}
              onChange={(event) => setReason(event.target.value)}
            />
          </div>

          {error ? (
            <div role="alert" className="ufa-admins-alert">
              {error}
            </div>
          ) : null}

          <div className="ufa-admins-dialog-foot">
            <button
              type="button"
              className="ufa-admins-btn-outline"
              data-clickable
              data-effect="cancel-invite-admin"
              disabled={submitting}
              onClick={onClose}
            >
              {copy.NEW_cancel}
            </button>
            <button
              type="submit"
              className="ufa-admins-btn-primary"
              data-clickable
              data-effect="submit-invite-admin"
              disabled={submitting}
            >
              {copy.NEW_sendInvite}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
