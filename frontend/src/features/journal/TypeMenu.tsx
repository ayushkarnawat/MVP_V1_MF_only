import { useEffect } from "react";
import { Plus } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import type { JournalType, PaletteKey, TypeKey } from "./types";
import styles from "./journal.module.css";

export interface TypeMenuProps {
  types: JournalType[];
  selectedKey?: TypeKey;
  selectedCustomId?: string | null;
  onSelect: (type: JournalType) => void;
  onCustom: () => void;
  onClose: () => void;
}

const PALETTE_VAR: Record<PaletteKey, string> = {
  violet: "var(--c5)",
  sky: "var(--c3)",
  amber: "var(--c6)",
  pink: "var(--c7)",
  teal: "var(--c2)",
  slate: "var(--ui-text-muted)",
};

function dotColor(type: JournalType): string {
  if (type.colour) return PALETTE_VAR[type.colour];
  if (type.token) return `var(${type.token})`;
  return "var(--ui-text-muted)";
}

export function TypeMenu({ types, selectedKey, selectedCustomId, onSelect, onCustom, onClose }: TypeMenuProps) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const builtins = types.filter((t) => t.key !== "custom" && !t.archived_at);
  const customs = types.filter((t) => t.key === "custom" && !t.archived_at);

  const isSelected = (t: JournalType) =>
    t.key === "custom" ? selectedKey === "custom" && selectedCustomId === t.id : selectedKey === t.key;

  return (
    <div className={styles.typeMenuPopover} data-testid="mf-02-type-menu" role="menu" aria-label={copy.noteType}>
      <div className={styles.typeMenuHeading}>{copy.noteType}</div>
      {builtins.map((t) => (
        <button
          key={t.key}
          type="button"
          role="menuitem"
          data-testid="mf-02-type-option"
          data-clickable=""
          data-effect="select"
          className={`${styles.typeOption} ${isSelected(t) ? styles.typeOptionSelected : ""}`}
          onClick={() => onSelect(t)}
        >
          <span className={styles.typeDot} style={{ backgroundColor: dotColor(t) }} aria-hidden="true" />
          <span>{t.label}</span>
        </button>
      ))}
      <div className={styles.typeMenuDivider} />
      {customs.length > 0 && <div className={styles.typeMenuHeading}>{copy.myTypes}</div>}
      {customs.map((t) => (
        <button
          key={t.id ?? t.label}
          type="button"
          role="menuitem"
          data-testid="mf-02-type-option"
          data-clickable=""
          data-effect="select"
          className={`${styles.typeOption} ${isSelected(t) ? styles.typeOptionSelected : ""}`}
          onClick={() => onSelect(t)}
        >
          <span className={styles.typeDot} style={{ backgroundColor: dotColor(t) }} aria-hidden="true" />
          <span>{t.label}</span>
        </button>
      ))}
      <button
        type="button"
        className={styles.typeMenuCustomBtn}
        data-clickable=""
        data-effect="open"
        onClick={onCustom}
      >
        <Plus size={15} aria-hidden="true" />
        <span>{copy.custom}</span>
        <span className={styles.navCount} style={{ marginLeft: "auto" }}>{copy.makeYourOwnType}</span>
      </button>
    </div>
  );
}
