import { type KeyboardEvent, useEffect, useId, useRef, useState } from "react";
import { decide, type RadarItem, type RadarStatus } from "./radarApi";
import { radarCopy as copy } from "./radarCopy";

export interface DecisionDialogProps {
  item: RadarItem;
  status: Exclude<RadarStatus, "new">;
  today: string;
  onClose: () => void;
  onSaved: (updated: RadarItem) => void;
}

export function DecisionDialog({
  item,
  status,
  today,
  onClose,
  onSaved,
}: DecisionDialogProps) {
  const titleId = useId();
  const deadlineId = useId();
  const noteId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);
  const deadlineRef = useRef<HTMLInputElement>(null);
  const noteRef = useRef<HTMLTextAreaElement>(null);
  const savingRef = useRef(false);

  const isAction = status === "action";
  const [deadline, setDeadline] = useState<string>(() =>
    // A date that has passed cannot be a deadline: the server refuses it, so do not offer it.
    isAction ? ([item.deadline, item.date_found].find((date) => date && date >= today) ?? "") : "",
  );
  const [note, setNote] = useState<string>("");
  const [saving, setSaving] = useState<boolean>(false);
  const [error, setError] = useState<boolean>(false);

  useEffect(() => {
    const prev = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    if (isAction) {
      deadlineRef.current?.focus();
    } else {
      noteRef.current?.focus();
    }
    return () => {
      prev?.focus();
    };
  }, [isAction]);

  const hasLetter = /\p{L}/u.test(note);
  const canSave = hasLetter && (!isAction || (deadline !== "" && deadline >= today));

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      onClose();
      return;
    }
    if (event.key !== "Tab" || !dialogRef.current) return;
    const focusables = Array.from(
      dialogRef.current.querySelectorAll<HTMLElement>(
        "button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex='-1'])",
      ),
    );
    if (focusables.length === 0) return;
    const index = focusables.indexOf(document.activeElement as HTMLElement);
    event.preventDefault();
    const nextIndex = event.shiftKey
      ? index <= 0
        ? focusables.length - 1
        : index - 1
      : index === -1 || index >= focusables.length - 1
        ? 0
        : index + 1;
    focusables[nextIndex].focus();
  }

  async function handleSave() {
    if (!canSave || saving || savingRef.current) return;
    savingRef.current = true;
    setSaving(true);
    setError(false);
    try {
      const updated = await decide(item.id, {
        status,
        deadline: isAction ? deadline : null,
        note,
      });
      onSaved(updated);
    } catch {
      setError(true);
    } finally {
      savingRef.current = false;
      setSaving(false);
    }
  }

  return (
    <div className="ufa-radar-ov">
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="ufa-radar-dlg"
        onKeyDown={handleKeyDown}
      >
        <h2 id={titleId} className="ufa-h2">
          {copy.decision.labels[status]}
        </h2>

        {isAction ? (
          <div>
            <label htmlFor={deadlineId} className="ufa-lbl">
              {copy.dialog.deadlineLabel}
            </label>
            {/* A span, because the app clears the border of a focused input that sits directly in a div. */}
            <span className="ufa-radar-field">
              <input
                ref={deadlineRef}
                id={deadlineId}
                type="date"
                className="ufa-inp"
                min={today}
                value={deadline}
                onChange={(event) => setDeadline(event.target.value)}
              />
            </span>
            <div className="ufa-hint">{copy.dialog.deadlineHint}</div>
          </div>
        ) : null}

        <div>
          <label htmlFor={noteId} className="ufa-lbl">
            {copy.dialog.noteLabel}
          </label>
          <textarea
            ref={noteRef}
            id={noteId}
            className={`ufa-inp${error ? " is-err" : ""}`}
            maxLength={500}
            value={note}
            onChange={(event) => setNote(event.target.value)}
          />
          {error ? (
            <div role="alert" className="ufa-hint ufa-hint-err">
              {copy.dialog.saveError}
            </div>
          ) : null}
        </div>

        <div className="ufa-radar-btns">
          <button
            type="button"
            data-clickable=""
            data-effect="save-radar-decision"
            className="ufa-btn"
            disabled={!canSave || saving}
            onClick={handleSave}
          >
            {saving ? copy.dialog.saving : copy.dialog.save}
          </button>
          <button
            type="button"
            data-clickable=""
            data-effect="cancel-radar-decision"
            className="ufa-btn ufa-btn-o"
            onClick={onClose}
          >
            {copy.dialog.cancel}
          </button>
        </div>
      </div>
    </div>
  );
}
