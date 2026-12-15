import { useId, useState } from "react";
import type { AdminNote } from "../../lib/adminModulesTypes";
import { Banner } from "../../ui/Banner";
import { ReasonField } from "../../ui/ReasonField";
import { addNote } from "./usersApi";
import { usersCopy as copy } from "./usersCopy";
import "./usersPage.css";

export interface NotesPanelProps {
  accountId: string;
  notes: AdminNote[];
  onNoteAdded?: (note: AdminNote) => void;
}

export function NotesPanel({ accountId, notes, onNoteAdded }: NotesPanelProps) {
  const [items, setItems] = useState<AdminNote[]>(notes);
  const [noteText, setNoteText] = useState("");
  const [reason, setReason] = useState("");
  const [noteError, setNoteError] = useState<string | null>(null);
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const noteId = useId();

  async function handleSubmit() {
    const trimmedNote = noteText.trim();
    const trimmedReason = reason.trim();
    setNoteError(trimmedNote ? null : copy.required);
    setReasonError(trimmedReason ? null : copy.required);
    if (!trimmedNote || !trimmedReason) return;

    setSubmitting(true);
    setSubmitError(null);
    try {
      await addNote(accountId, trimmedNote, trimmedReason);
      const created: AdminNote = {
        account_id: accountId,
        note: trimmedNote,
        by_admin_id: "",
        at: new Date().toISOString(),
      };
      setItems((prev) => [created, ...prev]);
      onNoteAdded?.(created);
      setNoteText("");
      setReason("");
    } catch {
      setSubmitError(copy.NEW_error);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="ufa-card">
      <h3 className="ufa-u-h3">{copy.NEW_notes}</h3>

      {items.length > 0 ? (
        <div className="ufa-u-notes-list">
          {items.map((item, index) => (
            <div key={`${item.at}-${index}`} className="ufa-u-note-item">
              <div>{item.note}</div>
              <div className="ufa-u-xs ufa-u-mu">
                {item.by_admin_id ? `${item.by_admin_id} · ` : ""}
                {item.at}
              </div>
            </div>
          ))}
        </div>
      ) : null}

      <div className="ufa-u-notes-form">
        <div>
          <label htmlFor={noteId} className="ufa-lbl">
            {copy.NEW_note}
          </label>
          <textarea
            id={noteId}
            data-testid="mf-ad-users-note"
            className={`ufa-inp ufa-reason-ta${noteError ? " is-err" : ""}`}
            aria-invalid={noteError ? true : undefined}
            value={noteText}
            onChange={(event) => setNoteText(event.target.value)}
          />
          {noteError ? (
            <div role="alert" className="ufa-hint ufa-hint-err">
              {noteError}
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

        {submitError ? (
          <Banner tone="neg" role="alert">
            {submitError}
          </Banner>
        ) : null}

        <div>
          <button
            type="button"
            className="ufa-btn ufa-btn-o ufa-btn-s"
            disabled={submitting}
            data-clickable=""
            data-effect="add-user-note"
            onClick={handleSubmit}
          >
            {copy.NEW_addNote}
          </button>
        </div>
      </div>
    </div>
  );
}
