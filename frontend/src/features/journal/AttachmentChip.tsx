import { FileText, X } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import styles from "./journalExtras.module.css";

export interface JournalAttachmentItem {
  id: string;
  name: string;
  mime?: string;
  size_bytes?: number;
}

export interface AttachmentChipProps {
  attachment: JournalAttachmentItem;
  onOpen: (id: string) => void;
  onRemove: (id: string) => void;
}

export function AttachmentChip({ attachment, onOpen, onRemove }: AttachmentChipProps) {
  return (
    <div className={styles.attachmentChip} data-testid="mf-02-attachment">
      <button
        type="button"
        className={styles.attachmentOpen}
        data-clickable=""
        data-effect="open-attachment"
        onClick={() => onOpen(attachment.id)}
      >
        <FileText size={14} aria-hidden="true" />
        <span>{attachment.name}</span>
      </button>
      <button
        type="button"
        className={styles.attachmentRemove}
        data-clickable=""
        data-effect="remove-attachment"
        aria-label={copy.NEW_remove}
        onClick={() => onRemove(attachment.id)}
      >
        <X size={13} aria-hidden="true" />
      </button>
    </div>
  );
}
