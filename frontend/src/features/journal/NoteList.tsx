import type { ReactNode, RefObject } from "react";
import { ChevronDown, Pin, Search } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import type { JournalType, JournalView, NoteListItem, PaletteKey } from "./types";
import styles from "./journal.module.css";

export interface NoteListProps {
  notes: NoteListItem[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  query: string;
  onQueryChange?: (q: string) => void;
  view: JournalView;
  types?: JournalType[];
  searchInputRef?: RefObject<HTMLInputElement | null>;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatDate(iso: string): string {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  const month = MONTHS[Number(m) - 1] ?? "";
  return `${d} ${month} ${y}`;
}

const PALETTE_VAR: Record<PaletteKey, string> = {
  violet: "var(--c5)",
  sky: "var(--c3)",
  amber: "var(--c6)",
  pink: "var(--c7)",
  teal: "var(--c2)",
  slate: "var(--ui-text-muted)",
};

const BUILTIN_VAR: Record<string, string> = {
  fund_note: "var(--c3)",
  goal: "var(--c1)",
  life_event: "var(--c7)",
  market_view: "var(--c6)",
  advisor_ca: "var(--c4)",
  idea_watchlist: "var(--c2)",
  lesson: "var(--c5)",
  free_note: "var(--ui-text-muted)",
};

function resolveTypeMeta(item: NoteListItem, types?: JournalType[]): { label: string; color: string } {
  const matched = types?.find((t) =>
    item.type_key === "custom" ? t.key === "custom" && t.id === item.custom_type_id : t.key === item.type_key,
  );
  if (matched) {
    const color = matched.colour ? PALETTE_VAR[matched.colour] : matched.token ? `var(${matched.token})` : "var(--ui-text-muted)";
    return { label: matched.label, color };
  }
  if (item.type_key === "custom") {
    return { label: item.custom_type_id ?? copy.customType, color: "var(--c5)" };
  }
  const label = copy.typeLabels[item.type_key] ?? item.type_key;
  return { label, color: BUILTIN_VAR[item.type_key] ?? "var(--ui-text-muted)" };
}

function highlightText(text: string, query: string): ReactNode {
  const q = query.trim();
  if (!q) return text;
  const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const re = new RegExp(`(${escaped})`, "gi");
  const parts = text.split(re);
  if (parts.length === 1) return text;
  return parts.map((part, idx) =>
    idx % 2 === 1 ? (
      <mark key={idx} className={styles.searchMark}>
        {part}
      </mark>
    ) : (
      part
    ),
  );
}

export function NoteList({ notes, selectedId, onSelect, query, onQueryChange, view, types, searchInputRef }: NoteListProps) {
  const trimmedQuery = query.trim();
  const countLabel = trimmedQuery
    ? copy.searchCount(notes.length, trimmedQuery)
    : view === "review_due"
      ? copy.reviewCount(notes.length)
      : copy.listCount(notes.length);

  return (
    <section className={styles.listPane} aria-label={copy.allNotes}>
      <div className={styles.listHeader}>
        <div className={styles.searchBox}>
          <Search size={15} aria-hidden="true" />
          <input
            ref={searchInputRef}
            type="search"
            className={styles.searchInput}
            data-testid="mf-02-search"
            aria-label={copy.search}
            placeholder={copy.search}
            value={query}
            onChange={(e) => onQueryChange?.(e.target.value)}
          />
          <span className={styles.shortcutHint}>{copy.shortcut}</span>
        </div>
        <div className={styles.listMetaRow}>
          <span data-testid="mf-02-list-count">{countLabel}</span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: "3px" }}>
            {copy.newest}
            <ChevronDown size={12} aria-hidden="true" />
          </span>
        </div>
      </div>

      <div className={styles.listScroll}>
        {notes.map((item) => {
          const isSelected = item.id === selectedId;
          const meta = resolveTypeMeta(item, types);
          return (
            <button
              key={item.id}
              type="button"
              className={`${styles.listItem} ${isSelected ? styles.listItemSelected : ""}`}
              data-testid="mf-02-list-item"
              data-clickable=""
              data-effect="select"
              aria-current={isSelected ? "true" : undefined}
              onClick={() => onSelect(item.id)}
            >
              <div className={styles.listItemTop}>
                <span className={styles.listItemType} style={{ color: meta.color }}>
                  <span className={styles.typeDotSmall} style={{ backgroundColor: meta.color }} aria-hidden="true" />
                  <span>{meta.label}</span>
                </span>
                <span className={styles.listItemDate}>
                  {item.pinned && <Pin size={12} aria-hidden="true" />}
                  <span>{formatDate(item.note_date)}</span>
                </span>
              </div>
              <h3 className={styles.listItemTitle}>{highlightText(item.title, query)}</h3>
              {item.excerpt && <div className={styles.listItemExcerpt}>{highlightText(item.excerpt, query)}</div>}
              {(item.chips.length > 0 || item.tags.length > 0) && (
                <div className={styles.listItemChips}>
                  {item.chips.map((chip) => (
                    <span key={chip} className={styles.listChip}>{chip}</span>
                  ))}
                  {item.tags.map((tag) => (
                    <span key={tag} className={styles.listChip}>{`#${tag}`}</span>
                  ))}
                </div>
              )}
            </button>
          );
        })}
      </div>
    </section>
  );
}
