import { Bell, Calendar, Link2, Tag } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import type { JournalNote } from "./types";
import styles from "./journal.module.css";

export interface NotePropertiesProps {
  note: JournalNote;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatDate(iso: string | null): string {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  const month = MONTHS[Number(m) - 1] ?? "";
  return `${d} ${month} ${y}`;
}

export function NoteProperties({ note }: NotePropertiesProps) {
  return (
    <div className={styles.propsGrid} data-testid="mf-02-props">
      <span className={styles.propLabel}>
        <Calendar size={14} aria-hidden="true" />
        <span>{copy.date}</span>
      </span>
      <span className={styles.propValue}>{formatDate(note.note_date)}</span>

      {note.links.length > 0 && (
        <>
          <span className={styles.propLabel}>
            <Link2 size={14} aria-hidden="true" />
            <span>{copy.linkedTo}</span>
          </span>
          <span className={styles.propValue}>
            {note.links.map((link) => (
              <span key={`${link.kind}:${link.target_id}`} className={styles.infoChip}>
                {link.label ?? link.target_id}
              </span>
            ))}
          </span>
        </>
      )}

      {note.tags.length > 0 && (
        <>
          <span className={styles.propLabel}>
            <Tag size={14} aria-hidden="true" />
            <span>{copy.propTags}</span>
          </span>
          <span className={styles.propValue}>
            {note.tags.map((tag) => (
              <span key={tag} className={styles.mutedChip}>{`#${tag}`}</span>
            ))}
          </span>
        </>
      )}

      {note.review_on && (
        <>
          <span className={styles.propLabel}>
            <Bell size={14} aria-hidden="true" />
            <span>{copy.reviewOn}</span>
          </span>
          <span className={styles.propValue}>
            <strong>{formatDate(note.review_on)}</strong>
            <span className={styles.navCount}>{copy.reminderByEmail}</span>
          </span>
        </>
      )}
    </div>
  );
}
