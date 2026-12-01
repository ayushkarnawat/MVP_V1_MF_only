import { PenLine } from "lucide-react";
import { openNote, type NotePrefill } from "../../lib/journal/noteIntent";
import { journalCopy } from "../../features/journal/journalCopy";
import styles from "../../features/journal/journalDrawer.module.css";

export interface NoteThisButtonProps {
  prefill: NotePrefill;
  label?: string;
  className?: string;
}

export function NoteThisButton({ prefill, label = journalCopy.noteThis, className }: NoteThisButtonProps) {
  return (
    <button
      type="button"
      data-testid="mf-02-note-this"
      data-clickable=""
      data-effect="open-note"
      className={className ? `${styles.noteThisBtn} ${className}` : styles.noteThisBtn}
      onClick={() => openNote(prefill)}
    >
      <PenLine size={13} aria-hidden="true" />
      <span>{label}</span>
    </button>
  );
}
