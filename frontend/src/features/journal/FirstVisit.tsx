import { BookOpen, Plus } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import type { TypeKey } from "./types";
import styles from "./journal.module.css";

export interface FirstVisitProps {
  onStart: (typeKey: TypeKey) => void;
}

const STARTER_TYPES: TypeKey[] = ["fund_note", "advisor_ca", "goal", "custom"];

export function FirstVisit({ onStart }: FirstVisitProps) {
  return (
    <div className={styles.firstVisitCard} data-testid="mf-02-first-visit">
      <span className={styles.firstVisitIcon} aria-hidden="true">
        <BookOpen size={26} />
      </span>
      <h2 className={styles.firstVisitTitle}>{copy.firstTitle}</h2>
      <p className={styles.firstVisitBody}>{copy.firstBody}</p>
      <div className={styles.starterRow}>
        {copy.starters.map((label, index) => (
          <button
            key={label}
            type="button"
            className={styles.secondaryBtn}
            data-testid="mf-02-starter"
            data-clickable=""
            data-effect="create"
            onClick={() => onStart(STARTER_TYPES[index] ?? "free_note")}
          >
            {index === copy.starters.length - 1 && <Plus size={14} aria-hidden="true" />}
            {label}
          </button>
        ))}
      </div>
    </div>
  );
}
