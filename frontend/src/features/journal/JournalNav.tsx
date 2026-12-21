import { Bell, BookOpen, Pin, Plus } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import type { JournalType, JournalView, PaletteKey, TypeKey } from "./types";
import styles from "./journal.module.css";

export interface JournalNavProps {
  types: JournalType[];
  tags: string[];
  counts: { all: number; pinned: number; review_due: number };
  activeView: JournalView;
  activeTypeKey: TypeKey | null;
  activeCustomTypeId: string | null;
  activeTag: string | null;
  onNewNote: () => void;
  onSelectView: (view: JournalView) => void;
  onSelectType: (type: JournalType) => void;
  onSelectTag: (tag: string) => void;
  onOpenCustomType: () => void;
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

export function JournalNav({
  types,
  tags,
  counts,
  activeView,
  activeTypeKey,
  activeCustomTypeId,
  activeTag,
  onNewNote,
  onSelectView,
  onSelectType,
  onSelectTag,
  onOpenCustomType,
}: JournalNavProps) {
  const builtins = types.filter((t) => t.key !== "custom" && !t.archived_at);
  const customs = types.filter((t) => t.key === "custom" && !t.archived_at);
  const hasSubFilter = activeTypeKey !== null || activeTag !== null;

  return (
    <nav className={styles.nav} aria-label={copy.title}>
      <button
        type="button"
        className={styles.newNoteBtn}
        data-testid="mf-02-new-note"
        data-clickable=""
        data-effect="create"
        onClick={onNewNote}
      >
        <Plus size={16} aria-hidden="true" />
        {copy.newNote}
      </button>

      <button
        type="button"
        className={`${styles.navRow} ${!hasSubFilter && activeView === "all" ? styles.navRowActive : ""}`}
        data-testid="mf-02-nav-all"
        data-clickable=""
        data-effect="filter"
        onClick={() => onSelectView("all")}
      >
        <span className={styles.navRowLabel}>
          <BookOpen size={16} aria-hidden="true" />
          <span>{copy.allNotes}</span>
        </span>
        <span className={styles.navCount}>{counts.all}</span>
      </button>

      <button
        type="button"
        className={`${styles.navRow} ${!hasSubFilter && activeView === "pinned" ? styles.navRowActive : ""}`}
        data-testid="mf-02-nav-pinned"
        data-clickable=""
        data-effect="filter"
        onClick={() => onSelectView("pinned")}
      >
        <span className={styles.navRowLabel}>
          <Pin size={16} aria-hidden="true" />
          <span>{copy.pinned}</span>
        </span>
        <span className={styles.navCount}>{counts.pinned}</span>
      </button>

      <button
        type="button"
        className={`${styles.navRow} ${!hasSubFilter && activeView === "review_due" ? styles.navRowActive : ""}`}
        data-testid="mf-02-nav-review-due"
        data-clickable=""
        data-effect="filter"
        onClick={() => onSelectView("review_due")}
      >
        <span className={styles.navRowLabel}>
          <Bell size={16} aria-hidden="true" />
          <span>{copy.reviewDue}</span>
        </span>
        <span className={styles.reviewCountChip}>{counts.review_due}</span>
      </button>

      <div className={styles.navSectionLabel}>{copy.types}</div>
      {builtins.map((t) => {
        const active = activeTypeKey === t.key;
        return (
          <button
            key={t.key}
            type="button"
            className={`${styles.navRow} ${active ? styles.navRowActive : ""}`}
            data-testid={`mf-02-nav-type-${t.key}`}
            data-clickable=""
            data-effect="filter"
            onClick={() => onSelectType(t)}
          >
            <span className={styles.navRowLabel}>
              <span className={styles.typeDot} style={{ backgroundColor: dotColor(t) }} aria-hidden="true" />
              <span>{t.label}</span>
            </span>
            <span className={styles.navCount}>{t.count}</span>
          </button>
        );
      })}

      <div className={styles.navSectionLabel}>{copy.myTypes}</div>
      {customs.map((t) => {
        const active = activeTypeKey === "custom" && activeCustomTypeId === t.id;
        return (
          <button
            key={t.id ?? t.label}
            type="button"
            className={`${styles.navRow} ${active ? styles.navRowActive : ""}`}
            data-testid={`mf-02-nav-type-${t.id}`}
            data-clickable=""
            data-effect="filter"
            onClick={() => onSelectType(t)}
          >
            <span className={styles.navRowLabel}>
              <span className={styles.typeDot} style={{ backgroundColor: dotColor(t) }} aria-hidden="true" />
              <span>{t.label}</span>
            </span>
            <span className={styles.navCount}>{t.count}</span>
          </button>
        );
      })}
      <button
        type="button"
        className={styles.customTypeBtn}
        data-clickable=""
        data-effect="open"
        onClick={onOpenCustomType}
      >
        <Plus size={14} aria-hidden="true" />
        <span>{copy.customType}</span>
      </button>

      <div className={styles.navSectionLabel}>{copy.tags}</div>
      <div className={styles.tagsWrap}>
        {tags.map((tag) => (
          <button
            key={tag}
            type="button"
            className={`${styles.tagChip} ${activeTag === tag ? styles.tagChipActive : ""}`}
            data-testid="mf-02-tag"
            data-clickable=""
            data-effect="filter"
            onClick={() => onSelectTag(tag)}
          >
            {`#${tag}`}
          </button>
        ))}
      </div>
    </nav>
  );
}
