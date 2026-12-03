import { useState, type KeyboardEvent } from "react";
import { AtSign, Calendar, Camera, CheckSquare, List, Quote, Table } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import styles from "./journalExtras.module.css";

export type InsertItemKey = "fundBlock" | "mention" | "taskList" | "table" | "blockquote" | "date" | "bulletList";

export interface InsertMenuProps {
  query?: string;
  onSelect: (key: InsertItemKey) => void;
  onClose?: () => void;
}

const INSERT_KEYS: InsertItemKey[] = [
  "fundBlock",
  "mention",
  "taskList",
  "table",
  "blockquote",
  "date",
  "bulletList",
];

const INSERT_ICONS: Record<InsertItemKey, typeof Camera> = {
  fundBlock: Camera,
  mention: AtSign,
  taskList: CheckSquare,
  table: Table,
  blockquote: Quote,
  date: Calendar,
  bulletList: List,
};

export function InsertMenu({ query = "", onSelect, onClose }: InsertMenuProps) {
  const [activeIndex, setActiveIndex] = useState(0);

  const normalized = query.trim().toLowerCase();
  const rows = INSERT_KEYS.map((key, idx) => ({
    key,
    label: copy.insertRows[idx][0],
    hint: copy.insertRows[idx][1],
    Icon: INSERT_ICONS[key],
  })).filter((item) => {
    if (!normalized) return true;
    return item.label.toLowerCase().includes(normalized) || item.hint.toLowerCase().includes(normalized);
  });

  const safeActive = rows.length > 0 ? Math.min(activeIndex, rows.length - 1) : 0;

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose?.();
      return;
    }
    if (rows.length === 0) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((prev) => (prev + 1) % rows.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((prev) => (prev - 1 + rows.length) % rows.length);
    } else if (event.key === "Enter") {
      event.preventDefault();
      onSelect(rows[safeActive].key);
    }
  }

  return (
    <div
      className={styles.insertMenu}
      data-testid="mf-02-insert-menu"
      role="listbox"
      aria-label={copy.insertHeading}
      tabIndex={-1}
      onKeyDown={handleKeyDown}
    >
      <div className={styles.insertHeader}>
        <span className={styles.insertHeading}>{copy.insertHeading}</span>
        <span className={styles.insertFilterHint}>{query || copy.insertFilter}</span>
      </div>
      {rows.map((item, idx) => {
        const Icon = item.Icon;
        const isActive = idx === safeActive;
        return (
          <button
            key={item.key}
            type="button"
            role="option"
            aria-selected={isActive}
            data-testid="mf-02-insert-row"
            data-clickable=""
            data-effect="insert-block"
            className={`${styles.insertRow} ${isActive ? styles.insertRowActive : ""}`}
            onMouseEnter={() => setActiveIndex(idx)}
            onClick={() => onSelect(item.key)}
          >
            <span className={styles.insertTile}>
              <Icon size={15} aria-hidden="true" />
            </span>
            <span className={styles.insertRowText}>
              <span className={styles.insertRowLabel}>{item.label}</span>
              {item.hint ? <span className={styles.insertRowHint}>{item.hint}</span> : null}
            </span>
          </button>
        );
      })}
    </div>
  );
}
