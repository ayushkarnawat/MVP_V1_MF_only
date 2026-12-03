import { formatPercent, formatRupees } from "../../lib/format";
import { journalCopy as copy } from "./journalCopy";
import styles from "./journalExtras.module.css";

export interface ContextData {
  fund_name: string;
  units: string;
  value: string;
  xirr: string;
  xray?: Array<{ label: string; value: string }>;
  notes: Array<{ id: string; title: string }>;
}

export interface ContextPanelProps {
  context: ContextData;
  onSelectNote: (noteId: string) => void;
}

function formatUnits(raw: string): string {
  const s = raw.trim();
  const match = s.match(/^([+-]?)(\d+)(?:\.(\d+))?$/);
  if (!match) return "—";
  const sign = match[1] === "-" ? "-" : "";
  const intStr = match[2];
  const fracStr = match[3];
  const grouped =
    intStr.length <= 3
      ? intStr
      : intStr.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + intStr.slice(-3);
  return fracStr !== undefined ? `${sign}${grouped}.${fracStr}` : `${sign}${grouped}`;
}

export function ContextPanel({ context, onSelectNote }: ContextPanelProps) {
  return (
    <aside className={styles.contextPanel} data-testid="mf-02-context" aria-label={copy.NEW_contextHoldings}>
      <section className={styles.contextSection}>
        <h3 className={styles.contextHeading}>{copy.NEW_contextHoldings}</h3>
        <div className={styles.contextFundName}>{context.fund_name}</div>
        <div>
          <div className={styles.contextRow}>
            <span className={styles.contextRowLabel}>{copy.units}</span>
            <span className={styles.contextRowValue}>{formatUnits(context.units)}</span>
          </div>
          <div className={styles.contextRow}>
            <span className={styles.contextRowLabel}>{copy.yourValue}</span>
            <span className={styles.contextRowValue}>{formatRupees(context.value)}</span>
          </div>
          <div className={styles.contextRow}>
            <span className={styles.contextRowLabel}>XIRR</span>
            <span className={styles.contextRowValue}>{formatPercent(context.xirr)}</span>
          </div>
        </div>
      </section>

      <section className={styles.contextSection}>
        <h3 className={styles.contextHeading}>{copy.NEW_contextNotes}</h3>
        <div className={styles.contextNotesList}>
          {context.notes.map((note) => (
            <button
              key={note.id}
              type="button"
              className={styles.contextNoteBtn}
              data-clickable=""
              data-effect="select-note"
              onClick={() => onSelectNote(note.id)}
            >
              {note.title}
            </button>
          ))}
        </div>
      </section>
    </aside>
  );
}
