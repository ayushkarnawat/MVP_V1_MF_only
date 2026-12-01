import { PenLine } from "lucide-react";
import { Link } from "react-router";
import { journalCopy } from "./journalCopy";
import type { ImportJournalSummary } from "./types";
import styles from "./journalDrawer.module.css";

export interface ImportJournalLineProps {
  summary: ImportJournalSummary | null | undefined;
}

export function ImportJournalLine({ summary }: ImportJournalLineProps) {
  if (!summary || summary.first_import || summary.count <= 0) {
    return null;
  }

  return (
    <div data-testid="mf-02-import-line" className={styles.importLine}>
      <PenLine size={15} aria-hidden="true" className={styles.importIcon} />
      <span className={styles.importText}>
        {journalCopy.importWorthNoting(summary.count, summary.kinds.join(", "))}
      </span>
      <Link to="/portfolio/mutual-funds/journal" className={styles.importLink}>
        {journalCopy.openJournal}
      </Link>
    </div>
  );
}
