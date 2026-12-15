import { useId, useState, type KeyboardEvent } from "react";
import { AdminPermissionError } from "../../lib/adminApi";
import type { Grant } from "../../lib/adminModulesTypes";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { ReasonField } from "../../ui/ReasonField";
import { Segmented, type SegmentedItem } from "../../ui/Segmented";
import { openBreakglass, requestBreakglass, type BreakglassState, type UsersAccount } from "./usersApi";
import { usersCopy as copy } from "./usersCopy";
import "./usersPage.css";

export interface BreakGlassDialogProps {
  account: UsersAccount;
  me?: AdminMe;
  initialData?: BreakglassState;
  onClose: () => void;
  onOpened: (grant: Grant) => void;
}

export function BreakGlassDialog({
  account,
  me,
  initialData,
  onClose,
  onOpened,
}: BreakGlassDialogProps) {
  const isOwner = me?.role === "owner";
  const [ticket, setTicket] = useState(initialData?.ticket ?? "");
  const [reason, setReason] = useState(initialData?.reason ?? "");
  const [minutes, setMinutes] = useState<30 | 120>(
    isOwner && initialData?.minutes === 120 ? 120 : 30
  );
  const [waitingOwner, setWaitingOwner] = useState(Boolean(initialData?.waiting_owner));
  const [approvalExpired, setApprovalExpired] = useState(false);
  const [ticketError, setTicketError] = useState<string | null>(null);
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const titleId = useId();
  const ticketId = useId();

  const durationItems: SegmentedItem<"30" | "120">[] = isOwner
    ? [
        { value: "30", label: copy.duration30 },
        { value: "120", label: copy.duration120 },
      ]
    : [{ value: "30", label: copy.duration30 }];

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      onClose();
    }
  }

  async function handleSubmit() {
    if (waitingOwner || submitting) return;
    const trimmedTicket = ticket.trim();
    const trimmedReason = reason.trim();
    setTicketError(trimmedTicket ? null : copy.required);
    setReasonError(trimmedReason ? null : copy.required);
    if (!trimmedTicket || !trimmedReason) return;

    setSubmitting(true);
    setSubmitError(null);
    setApprovalExpired(false);
    try {
      await requestBreakglass(account.account_id, {
        ticket: trimmedTicket,
        reason: trimmedReason,
        minutes,
      });
      if (isOwner) {
        const grant = await openBreakglass(account.account_id, trimmedReason);
        onOpened(grant);
      } else {
        setWaitingOwner(true);
      }
    } catch (err) {
      if (err instanceof AdminPermissionError && err.detail) {
        if (err.detail === copy.NEW_approvalExpired) {
          setApprovalExpired(true);
          setWaitingOwner(false);
        } else {
          setSubmitError(err.detail);
        }
      } else {
        setSubmitError(copy.NEW_error);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <div className="ufa-u-ov" aria-hidden="true" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        data-testid="mf-ad-users-breakglass-dialog"
        className="ufa-u-dlg"
        onKeyDown={handleKeyDown}
      >
        <div className="ufa-u-fb">
          <h2 id={titleId} className="ufa-h2">
            {copy.breakglassTitle}
          </h2>
          <button
            type="button"
            className="ufa-drawer-close"
            aria-label={copy.cancel}
            data-clickable=""
            data-effect="close-breakglass-dialog"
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

        <div className="ufa-u-sm ufa-u-mu">{copy.portfolioWarning(account.email_masked)}</div>

        <div>
          <label htmlFor={ticketId} className="ufa-lbl">
            {copy.ticket}
          </label>
          <input
            id={ticketId}
            type="text"
            className={`ufa-inp ufa-u-field-inp${ticketError ? " is-err" : ""}`}
            aria-invalid={ticketError ? true : undefined}
            value={ticket}
            onChange={(event) => setTicket(event.target.value)}
          />
          {ticketError ? (
            <div role="alert" className="ufa-hint ufa-hint-err">
              {ticketError}
            </div>
          ) : null}
        </div>

        <ReasonField
          value={reason}
          onChange={setReason}
          label={copy.reason}
          requiredLabel={copy.required}
          hint={copy.reasonHint}
          error={reasonError}
        />

        <div className="ufa-u-rw">
          <span className="ufa-u-sm">{copy.accessLasts}</span>
          <Segmented
            value={String(minutes) as "30" | "120"}
            onChange={(val) => setMinutes(val === "120" && isOwner ? 120 : 30)}
            items={durationItems}
            ariaLabel={copy.accessLasts}
          />
        </div>

        <Banner tone="warn">{copy.accessWarning}</Banner>

        {waitingOwner ? (
          <Banner tone="info" role="status">
            {copy.NEW_waitingOwner}
          </Banner>
        ) : null}

        {approvalExpired ? (
          <Banner tone="warn" role="status">
            {copy.NEW_approvalExpired}
          </Banner>
        ) : null}

        {submitError ? (
          <Banner tone="neg" role="alert">
            {submitError}
          </Banner>
        ) : null}

        <div className="ufa-u-dlg-actions">
          <button
            type="button"
            className="ufa-btn ufa-u-btn-grow"
            aria-disabled={waitingOwner ? "true" : undefined}
            disabled={submitting}
            data-clickable=""
            data-effect="submit-breakglass"
            onClick={handleSubmit}
          >
            {copy.openReadOnly}
          </button>
          <button
            type="button"
            className="ufa-btn ufa-btn-o"
            data-clickable=""
            data-effect="cancel-breakglass"
            onClick={onClose}
          >
            {copy.cancel}
          </button>
        </div>
      </div>
    </>
  );
}
