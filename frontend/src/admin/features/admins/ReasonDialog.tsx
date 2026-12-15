import { type FormEvent, useEffect, useRef, useState } from "react";
import type { AdminRole } from "../../lib/adminTypes";
import { adminsCopy as copy } from "./adminsCopy";
import { roleLabel } from "./AdminsTable";

export type ReasonActionKind = "role" | "deactivate" | "reset" | "session";

interface ReasonDialogProps {
  action: ReasonActionKind;
  targetName: string;
  initialRole?: AdminRole;
  onClose: () => void;
  onConfirm: (reason: string, role?: AdminRole) => Promise<void>;
}

const ROLES: AdminRole[] = ["owner", "ops", "support", "reviewer"];

function dialogTitle(action: ReasonActionKind): string {
  switch (action) {
    case "role":
      return copy.NEW_changeRole;
    case "deactivate":
      return copy.NEW_deactivate;
    case "reset":
      return copy.NEW_resetSecondFactor;
    case "session":
      return copy.NEW_endSession;
  }
}

export function ReasonDialog({
  action,
  targetName,
  initialRole = "ops",
  onClose,
  onConfirm,
}: ReasonDialogProps) {
  const [role, setRole] = useState<AdminRole>(initialRole);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const roleRef = useRef<HTMLSelectElement>(null);
  const reasonRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const previousFocus = document.activeElement as HTMLElement | null;
    if (action === "role") {
      roleRef.current?.focus();
    } else {
      reasonRef.current?.focus();
    }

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
  }, [action, onClose, submitting]);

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
      await onConfirm(trimmedReason, action === "role" ? role : undefined);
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
        aria-labelledby="ufa-admins-reason-title"
      >
        <div className="ufa-admins-dialog-head">
          <h2 id="ufa-admins-reason-title" className="ufa-admins-dialog-title">
            {dialogTitle(action)}
          </h2>
        </div>

        <div className="ufa-admins-muted">{targetName}</div>

        <form className="ufa-admins-form" noValidate onSubmit={handleSubmit}>
          {action === "role" ? (
            <div className="ufa-admins-field">
              <label
                className="ufa-admins-label"
                htmlFor="ufa-admins-reason-role"
              >
                {copy.NEW_role}
              </label>
              <select
                ref={roleRef}
                id="ufa-admins-reason-role"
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
          ) : null}

          <div className="ufa-admins-field">
            <label
              className="ufa-admins-label"
              htmlFor="ufa-admins-reason-input"
            >
              {copy.NEW_reason}
            </label>
            <textarea
              ref={reasonRef}
              id="ufa-admins-reason-input"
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
              data-effect="cancel-admin-reason"
              disabled={submitting}
              onClick={onClose}
            >
              {copy.NEW_cancel}
            </button>
            <button
              type="submit"
              className="ufa-admins-btn-primary"
              data-clickable
              data-effect="confirm-admin-reason"
              disabled={submitting}
            >
              {copy.NEW_confirm}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
