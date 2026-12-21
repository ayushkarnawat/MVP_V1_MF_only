import { useEffect, useId, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Check, ChevronRight, FileText, Info, Link2, X } from "lucide-react";
import { sameNameAs } from "@/features/profile-v2/lib/duplicateName";
import { addMemberCopy, type AddMemberRelationship } from "./addMemberCopy";
import styles from "./AddMemberDialog.module.css";

export interface AddMemberDialogProps {
  isOpen: boolean;
  existingNames: readonly string[];
  mfCentralOn: boolean;
  firstNameFor: (name: string) => string;
  onCreate: (
    name: string,
    relationship: AddMemberRelationship,
    otherLabel?: string,
  ) => Promise<{ id: string; name: string }>;
  onCreated?: (member: { id: string; name: string }) => void;
  onAddStatement: (id: string) => void;
  onFetchMfCentral?: (id: string) => void;
  onLater: () => void;
  onClose: () => void;
  carryOn?: boolean;
}

const CREATE_FAILURE_MESSAGE = "Could not add this person. Please try again.";

export function AddMemberDialog({
  isOpen,
  existingNames,
  mfCentralOn,
  firstNameFor,
  onCreate,
  onCreated,
  onAddStatement,
  onFetchMfCentral,
  onLater,
  onClose,
  carryOn = false,
}: AddMemberDialogProps) {
  const [name, setName] = useState("");
  const [relationship, setRelationship] = useState<AddMemberRelationship | null>(null);
  const [otherLabel, setOtherLabel] = useState("");
  const [otherError, setOtherError] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [createdMember, setCreatedMember] = useState<{ id: string; name: string } | null>(null);

  const headingId = useId();
  const nameId = useId();
  const nameWarnId = useId();
  const otherId = useId();
  const otherErrorId = useId();

  const dialogRef = useRef<HTMLDivElement>(null);
  const nameInputRef = useRef<HTMLInputElement>(null);
  const otherInputRef = useRef<HTMLInputElement>(null);
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  });

  useEffect(() => {
    if (!isOpen) return;
    setName("");
    setRelationship(null);
    setOtherLabel("");
    setOtherError(false);
    setSubmitError(null);
    setSubmitting(false);
    setCreatedMember(null);

    const previousFocus = document.activeElement as HTMLElement | null;
    nameInputRef.current?.focus();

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
  }, [isOpen]);

  if (!isOpen) return null;

  const trimmedName = name.trim();
  const duplicateMatch = sameNameAs(existingNames, name);
  const canSubmit = trimmedName.length > 0 && relationship !== null;

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!canSubmit || submitting || relationship === null) return;

    const trimmedOther = otherLabel.trim();
    if (relationship === "other" && !trimmedOther) {
      setOtherError(true);
      otherInputRef.current?.focus();
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    try {
      const created = await onCreate(
        trimmedName,
        relationship,
        relationship === "other" ? trimmedOther : undefined,
      );
      if (carryOn) {
        onCreated?.(created);
        return;
      }
      setCreatedMember(created);
    } catch {
      setSubmitError(CREATE_FAILURE_MESSAGE);
      setSubmitting(false);
    }
  }

  const first = createdMember ? firstNameFor(createdMember.name) : "";

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div
        ref={dialogRef}
        className={styles.dialog}
        role="dialog"
        aria-modal="true"
        aria-labelledby={headingId}
        data-testid="mf-a-dialog"
        onClick={(event) => event.stopPropagation()}
      >
        {createdMember ? (
          <div className={styles.form} data-testid="mf-a-success">
            <span className={styles.successCheck} aria-hidden="true">
              <Check size={24} />
            </span>
            <div>
              <h2 id={headingId} className={styles.title}>
                {addMemberCopy.successTitle(first)}
              </h2>
              <p className={styles.successBody}>{addMemberCopy.successBody}</p>
            </div>
            <div className={styles.actionList}>
              <button
                type="button"
                className={`${styles.actionRow} ${styles.actionRowPrimary}`}
                data-testid="mf-am-success-add"
                data-clickable=""
                data-effect="navigate"
                onClick={() => onAddStatement(createdMember.id)}
              >
                <span className={`${styles.actionIcon} ${styles.actionIconPos}`} aria-hidden="true">
                  <FileText size={18} />
                </span>
                <span className={styles.actionText}>
                  <span className={styles.actionTitle}>{addMemberCopy.addStatement(first)}</span>
                  <span className={styles.actionSub} style={{ display: "block" }}>
                    {addMemberCopy.addStatementDetail}
                  </span>
                </span>
                <ChevronRight size={16} className={styles.actionChevron} aria-hidden="true" />
              </button>

              {mfCentralOn && (
                <button
                  type="button"
                  className={`${styles.actionRow} ${styles.actionRowInfo}`}
                  data-testid="mf-am-success-mfc"
                  data-clickable=""
                  data-effect="navigate"
                  onClick={() => onFetchMfCentral?.(createdMember.id)}
                >
                  <span className={`${styles.actionIcon} ${styles.actionIconInfo}`} aria-hidden="true">
                    <Link2 size={18} />
                  </span>
                  <span className={styles.actionText}>
                    <span className={styles.actionTitle}>{addMemberCopy.fetchMfCentral}</span>
                    <span className={styles.actionSub} style={{ display: "block" }}>
                      {addMemberCopy.fetchMfCentralDetail(first)}
                    </span>
                  </span>
                  <ChevronRight size={16} className={styles.actionChevron} aria-hidden="true" />
                </button>
              )}
            </div>

            <div className={styles.successFooter}>
              <span className={styles.laterDetail}>{addMemberCopy.laterDetail}</span>
              <button
                type="button"
                className={styles.btnGhost}
                data-testid="mf-am-success-later"
                data-clickable=""
                data-effect="close"
                onClick={onLater}
              >
                {addMemberCopy.later}
              </button>
            </div>
          </div>
        ) : (
          <form className={styles.form} onSubmit={handleSubmit} noValidate>
            <div className={styles.header}>
              <div>
                <h2 id={headingId} className={styles.title}>
                  {addMemberCopy.title}
                </h2>
                <p className={styles.subtitle}>{addMemberCopy.subtitle}</p>
              </div>
              <button
                type="button"
                className={styles.closeBtn}
                aria-label="Close"
                data-clickable=""
                data-effect="close"
                onClick={onClose}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>

            <div>
              <label htmlFor={nameId} className={styles.label}>
                {addMemberCopy.fullName}
              </label>
              <div className={`${styles.inputBox} ${duplicateMatch ? styles.inputWarn : ""}`}>
                <input
                  id={nameId}
                  ref={nameInputRef}
                  type="text"
                  className={styles.input}
                  data-testid="mf-a-name"
                  placeholder={addMemberCopy.namePlaceholder}
                  value={name}
                  aria-describedby={duplicateMatch ? nameWarnId : undefined}
                  onChange={(event) => {
                    setName(event.target.value);
                    if (submitError) setSubmitError(null);
                  }}
                />
              </div>
              {duplicateMatch && (
                <div
                  id={nameWarnId}
                  className={`${styles.hint} ${styles.hintWarn}`}
                  data-testid="mf-a-name-warn"
                >
                  {addMemberCopy.duplicateWarning(duplicateMatch)}
                </div>
              )}
            </div>

            <div>
              <div className={styles.label}>{addMemberCopy.relationship}</div>
              <div className={styles.chips}>
                {addMemberCopy.relationships.map((rel) => {
                  const selected = relationship === rel.value;
                  return (
                    <button
                      key={rel.value}
                      type="button"
                      className={`${styles.chip} ${selected ? styles.chipSelected : ""}`}
                      data-testid="mf-a-rel-chip"
                      data-value={rel.value}
                      data-clickable=""
                      data-effect="open"
                      aria-pressed={selected}
                      onClick={() => {
                        setRelationship(rel.value);
                        if (rel.value !== "other") {
                          setOtherError(false);
                        }
                        if (submitError) setSubmitError(null);
                      }}
                    >
                      {rel.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {relationship === "other" && (
              <div>
                <label htmlFor={otherId} className={styles.label}>
                  {addMemberCopy.otherLabel}
                </label>
                <div className={`${styles.inputBox} ${otherError ? styles.inputError : ""}`}>
                  <input
                    id={otherId}
                    ref={otherInputRef}
                    type="text"
                    className={styles.input}
                    data-testid="mf-a-other-label"
                    placeholder={addMemberCopy.otherPlaceholder}
                    value={otherLabel}
                    aria-invalid={otherError ? "true" : undefined}
                    aria-describedby={otherError ? otherErrorId : undefined}
                    onChange={(event) => {
                      const next = event.target.value;
                      setOtherLabel(next);
                      if (otherError && next.trim().length > 0) {
                        setOtherError(false);
                      }
                      if (submitError) setSubmitError(null);
                    }}
                  />
                </div>
                {otherError && (
                  <div
                    id={otherErrorId}
                    className={`${styles.hint} ${styles.hintError}`}
                    data-testid="mf-a-other-error"
                  >
                    {addMemberCopy.otherError}
                  </div>
                )}
              </div>
            )}

            <div className={styles.banner} data-testid="mf-a-banner">
              <Info size={16} className={styles.bannerIcon} aria-hidden="true" />
              <span>{addMemberCopy.banner}</span>
            </div>

            {submitError && (
              <div className={styles.alertError} role="alert">
                {submitError}
              </div>
            )}

            <div className={styles.footer}>
              <button
                type="button"
                className={styles.btnGhost}
                data-testid="mf-a-cancel"
                data-clickable=""
                data-effect="close"
                onClick={onClose}
              >
                {addMemberCopy.cancel}
              </button>
              <button
                type="submit"
                className={styles.btnPrimary}
                data-testid="mf-a-submit"
                data-clickable=""
                data-effect="submit"
                disabled={!canSubmit || submitting}
              >
                {duplicateMatch ? addMemberCopy.addAnyway : addMemberCopy.submit}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
