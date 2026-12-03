import { useEffect, useId, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Clock, X } from "lucide-react";
import type { HouseholdMember } from "@/features/auth/types";
import { addMemberCopy } from "./addMemberCopy";

export interface MfCentralFetchDialogProps {
  member: HouseholdMember;
  firstName: string;
  onClose: () => void;
  onContinue: (channel: "mobile" | "email", contact: string, panValue: string) => void;
}

export function MfCentralFetchDialog({
  member,
  firstName,
  onClose,
  onContinue,
}: MfCentralFetchDialogProps) {
  const [panValue, setPanValue] = useState("");
  const [channel, setChannel] = useState<"mobile" | "email">("mobile");
  const [contact, setContact] = useState("");

  const headingId = useId();
  const panId = useId();
  const contactId = useId();

  const dialogRef = useRef<HTMLDivElement>(null);
  const panInputRef = useRef<HTMLInputElement>(null);
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  });

  useEffect(() => {
    const previousFocus = document.activeElement as HTMLElement | null;
    panInputRef.current?.focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onCloseRef.current();
        return;
      }
      if (event.key === "Tab") {
        const focusable = Array.from(
          dialogRef.current?.querySelectorAll<HTMLElement>(
            'button:not([disabled]), [href], input:not([disabled]), select, textarea, [tabindex="0"]',
          ) ?? [],
        );
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
      if (previousFocus?.isConnected) {
        previousFocus.focus();
      }
    };
  }, []);

  const canContinue = panValue.trim().length > 0 && contact.trim().length > 0;
  const contactLabel =
    channel === "mobile" ? addMemberCopy.mobileContactLabel : addMemberCopy.email;

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!canContinue) return;
    onContinue(channel, contact.trim(), panValue);
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[var(--ui-text)]/45 p-4">
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={headingId}
        data-testid="mf-am-mfc"
        data-member-id={member.id}
        className="flex max-h-[calc(100vh-32px)] w-[500px] max-w-[calc(100vw-32px)] flex-col gap-4 overflow-y-auto rounded-2xl bg-[var(--ui-elevated)] p-6 text-sm leading-[1.45] text-[var(--ui-text)] shadow-2xl motion-reduce:transition-none"
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2
              id={headingId}
              className="m-0 font-heading text-lg font-semibold leading-[1.3] text-[var(--ui-text)]"
            >
              {addMemberCopy.fetchTitle(firstName)}
            </h2>
            <p className="mt-1 text-[12.5px] text-[var(--ui-text-muted)]">
              {addMemberCopy.fetchSubtitle}
            </p>
          </div>
          <button
            type="button"
            aria-label={addMemberCopy.cancel}
            data-clickable=""
            data-effect="close"
            onClick={onClose}
            className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-[var(--ui-text-muted)] hover:bg-[var(--ui-row-hover)] hover:text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div>
            <label
              htmlFor={panId}
              className="mb-1.5 flex items-center gap-1.5 text-[13px] font-semibold text-[var(--ui-text)]"
            >
              {addMemberCopy.panLabel(firstName)}
            </label>
            <div className="flex h-10 items-center rounded-[10px] border border-[var(--shell-border-input,var(--ui-disabled-border))] bg-[var(--ui-elevated)] px-3 focus-within:border-[var(--shell-accent,var(--ui-focus))] focus-within:shadow-[0_0_0_3px_var(--pos-bg)]">
              <input
                ref={panInputRef}
                id={panId}
                data-testid="mf-am-mfc-pan"
                type="password"
                autoComplete="off"
                value={panValue}
                onChange={event => setPanValue(event.target.value)}
                className="w-full border-0 bg-transparent p-0 font-mono text-sm tracking-[0.08em] text-[var(--ui-text)] outline-none"
              />
            </div>
            <p className="mt-[5px] text-xs text-[var(--ui-text-muted)]">
              {addMemberCopy.panDetail(firstName)}
            </p>
          </div>

          <div>
            <div className="mb-1.5 flex items-center gap-1.5 text-[13px] font-semibold text-[var(--ui-text)]">
              {addMemberCopy.otpChannel}
            </div>
            <div className="inline-flex gap-0.5 rounded-[10px] border border-[var(--ui-divider)] bg-[var(--ui-card)] p-[3px]">
              <button
                type="button"
                data-testid="mf-am-mfc-channel-mobile"
                data-clickable=""
                data-effect="open"
                aria-pressed={channel === "mobile"}
                onClick={() => setChannel("mobile")}
                className={`rounded-[8px] px-3 py-[5px] text-[13px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none ${
                  channel === "mobile"
                    ? "bg-[var(--ui-elevated)] font-semibold text-[var(--ui-text)] shadow-sm"
                    : "font-medium text-[var(--ui-text-muted)] hover:text-[var(--ui-text)]"
                }`}
              >
                {addMemberCopy.mobile}
              </button>
              <button
                type="button"
                data-testid="mf-am-mfc-channel-email"
                data-clickable=""
                data-effect="open"
                aria-pressed={channel === "email"}
                onClick={() => setChannel("email")}
                className={`rounded-[8px] px-3 py-[5px] text-[13px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none ${
                  channel === "email"
                    ? "bg-[var(--ui-elevated)] font-semibold text-[var(--ui-text)] shadow-sm"
                    : "font-medium text-[var(--ui-text-muted)] hover:text-[var(--ui-text)]"
                }`}
              >
                {addMemberCopy.email}
              </button>
            </div>
            <p className="mt-[5px] text-xs text-[var(--ui-text-muted)]">
              {addMemberCopy.otpChannelDetail(firstName)}
            </p>
          </div>

          <div>
            <label
              htmlFor={contactId}
              className="mb-1.5 flex items-center gap-1.5 text-[13px] font-semibold text-[var(--ui-text)]"
            >
              {contactLabel}
            </label>
            <div className="flex h-10 items-center rounded-[10px] border border-[var(--shell-border-input,var(--ui-disabled-border))] bg-[var(--ui-elevated)] px-3 focus-within:border-[var(--shell-accent,var(--ui-focus))] focus-within:shadow-[0_0_0_3px_var(--pos-bg)]">
              <input
                id={contactId}
                data-testid="mf-am-mfc-contact"
                type={channel === "email" ? "email" : "tel"}
                value={contact}
                onChange={event => setContact(event.target.value)}
                className="w-full border-0 bg-transparent p-0 text-sm text-[var(--ui-text)] outline-none"
              />
            </div>
            <p className="mt-[5px] text-xs text-[var(--ui-text-muted)]">
              {addMemberCopy.mobileContactDetail}
            </p>
          </div>

          <div className="flex items-start gap-2.5 rounded-xl border border-[var(--warn)] bg-[var(--warn-bg)] px-3.5 py-3 text-[13px] leading-[1.45] text-[var(--ui-text)]">
            <Clock size={16} aria-hidden="true" className="mt-0.5 shrink-0 text-[var(--warn-text)]" />
            <span>{addMemberCopy.fetchLimitNote}</span>
          </div>

          <div className="flex items-center justify-end gap-2.5">
            <button
              type="button"
              data-testid="mf-am-mfc-cancel"
              data-clickable=""
              data-effect="close"
              onClick={onClose}
              className="inline-flex h-10 items-center justify-center gap-[7px] whitespace-nowrap rounded-[10px] border border-transparent bg-transparent px-4 text-sm font-semibold text-[var(--shell-text-body,var(--ui-text-muted))] hover:bg-[var(--ui-row-hover)] hover:text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
            >
              {addMemberCopy.cancel}
            </button>
            <button
              type="submit"
              data-testid="mf-am-mfc-continue"
              data-clickable=""
              data-effect="submit"
              disabled={!canContinue}
              className="inline-flex h-10 items-center justify-center gap-[7px] whitespace-nowrap rounded-[10px] border border-[var(--info-text)] bg-[var(--info-text)] px-4 text-sm font-semibold text-[var(--ui-tooltip-text)] disabled:cursor-not-allowed disabled:border-[var(--ui-divider)] disabled:bg-[var(--ui-divider)] disabled:text-[var(--ui-disabled-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
            >
              {addMemberCopy.continueToMfCentral}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
