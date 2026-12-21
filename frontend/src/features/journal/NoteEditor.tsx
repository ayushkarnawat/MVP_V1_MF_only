import { useEffect, useMemo, useRef, useState } from "react";
import { Node, mergeAttributes } from "@tiptap/core";
import Mention from "@tiptap/extension-mention";
import Placeholder from "@tiptap/extension-placeholder";
import { Table, TableCell, TableHeader, TableRow } from "@tiptap/extension-table";
import TaskItem from "@tiptap/extension-task-item";
import TaskList from "@tiptap/extension-task-list";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Bell, Camera, Check, ChevronDown, Download, History, MoreHorizontal, Pin, Sparkles } from "lucide-react";
import { EditorToolbar } from "./EditorToolbar";
import { InsertMenu } from "./InsertMenu";
import { NoteProperties } from "./NoteProperties";
import { ReviewBanner } from "./ReviewBanner";
import { journalCopy as copy } from "./journalCopy";
import type { EditorDoc, EditorNode, JournalNote, JournalType, MentionItem, NoteChanges, PaletteKey, SaveState } from "./types";
import styles from "./journal.module.css";

export interface SuggestionDraftPayload {
  title: string;
  myTake: string;
  action: string;
  actionDone: boolean;
}

export interface NoteEditorProps {
  note: JournalNote;
  types?: JournalType[];
  saveState: SaveState;
  conflict?: JournalNote | null;
  today?: string;
  mentions?: MentionItem[];
  onChange: (changes: NoteChanges) => void;
  onType: () => void;
  onHistory: () => void;
  onTogglePin?: () => void;
  onNoteReplace?: (note: JournalNote) => void;
  onSaveSuggestionDraft?: (payload: SuggestionDraftPayload) => Promise<void> | void;
  onDiscardDraft?: () => void;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatDate(iso: string | undefined | null): string {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  const month = MONTHS[Number(m) - 1] ?? "";
  return `${d} ${month} ${y}`;
}

function formatInr(raw: unknown): string {
  if (raw === null || raw === undefined || raw === "") return "";
  const num = Number(String(raw));
  if (Number.isNaN(num)) return String(raw);
  const str = String(raw);
  const dec = str.includes(".") ? str.split(".")[1].length : 0;
  return `₹${num.toLocaleString("en-IN", { minimumFractionDigits: dec, maximumFractionDigits: dec })}`;
}

function formatUnits(raw: unknown): string {
  if (raw === null || raw === undefined || raw === "") return "";
  const num = Number(String(raw));
  if (Number.isNaN(num)) return String(raw);
  const str = String(raw);
  const dec = str.includes(".") ? str.split(".")[1].length : 0;
  return num.toLocaleString("en-IN", { minimumFractionDigits: dec, maximumFractionDigits: dec });
}

function formatChangePct(raw: unknown): string {
  if (raw === null || raw === undefined || raw === "") return "";
  const str = String(raw);
  const num = Number(str);
  if (Number.isNaN(num)) return str;
  const prefix = num > 0 && !str.startsWith("+") ? "+" : "";
  return `${prefix}${str}%`;
}

function SnapshotCard({ attrs }: { attrs: Record<string, unknown> }) {
  const capturedOn = formatDate(String(attrs.captured_on ?? "")).toUpperCase();
  const nav = formatInr(attrs.nav);
  const value = formatInr(attrs.value);
  const units = formatUnits(attrs.units);
  const pct = formatChangePct(attrs.nav_change_pct);

  return (
    <div className={styles.snapshotCard} data-testid="mf-02-snapshot" contentEditable={false}>
      <div className={styles.snapshotHeader}>
        <span className={styles.snapshotTitle}>
          <Camera size={14} aria-hidden="true" />
          <span>{copy.snapshotHeading(capturedOn)}</span>
        </span>
        <span className={styles.navCount}>{copy.captured}</span>
      </div>
      <div className={styles.snapshotGrid}>
        <div className={styles.snapshotCell}>
          <div className={styles.navCount}>{copy.nav}</div>
          <div className={styles.snapshotVal}>{nav}</div>
        </div>
        <div className={styles.snapshotCell}>
          <div className={styles.navCount}>{copy.yourValue}</div>
          <div className={styles.snapshotVal}>{value}</div>
        </div>
        <div className={styles.snapshotCell}>
          <div className={styles.navCount}>{copy.units}</div>
          <div className={styles.snapshotVal}>{units}</div>
        </div>
        <div className={styles.snapshotCell}>
          <div className={styles.navCount}>{copy.sinceThen}</div>
          <div className={`${styles.snapshotVal} ${styles.posText}`}>
            {`${copy.nav} ${pct}`}
          </div>
        </div>
      </div>
    </div>
  );
}

const FundBlockNode = Node.create({
  name: "fundBlock",
  group: "block",
  atom: true,
  addAttributes() {
    return {
      scheme_id: { default: "" },
      captured_on: { default: "" },
      nav: { default: "" },
      value: { default: "" },
      units: { default: "" },
      nav_change_pct: { default: "" },
    };
  },
  parseHTML() {
    return [{ tag: "div[data-fund-block]" }];
  },
  renderHTML({ HTMLAttributes }) {
    return ["div", mergeAttributes(HTMLAttributes, { "data-fund-block": "" })];
  },
});

const FactsBlockNode = Node.create({
  name: "factsBlock",
  group: "block",
  atom: true,
  addAttributes() {
    return {
      source: { default: "" },
      months: { default: [] },
      common_holdings: { default: [] },
      shared_stocks: { default: [] },
    };
  },
  parseHTML() {
    return [{ tag: "div[data-facts-block]" }];
  },
  renderHTML({ HTMLAttributes }) {
    return ["div", mergeAttributes(HTMLAttributes, { "data-facts-block": "" })];
  },
});

const AttachmentNode = Node.create({
  name: "attachment",
  group: "block",
  atom: true,
  addAttributes() {
    return { id: { default: "" }, name: { default: "" }, mime: { default: "" }, size_bytes: { default: 0 } };
  },
  parseHTML() {
    return [{ tag: "div[data-attachment]" }];
  },
  renderHTML({ HTMLAttributes }) {
    return ["div", mergeAttributes(HTMLAttributes, { "data-attachment": "" })];
  },
});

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

function resolveTypeMeta(note: JournalNote, types?: JournalType[]): { label: string; color: string } {
  const matched = types?.find((t) =>
    note.type_key === "custom" ? t.key === "custom" && t.id === note.custom_type_id : t.key === note.type_key,
  );
  if (matched) {
    const color = matched.colour ? PALETTE_VAR[matched.colour] : matched.token ? `var(${matched.token})` : "var(--ui-text-muted)";
    return { label: matched.label, color };
  }
  const label = note.type_key === "custom" ? note.custom_type_id ?? copy.customType : copy.typeLabels[note.type_key];
  return { label, color: BUILTIN_VAR[note.type_key] ?? "var(--ui-text-muted)" };
}

function findFactsAttrs(doc: EditorNode | undefined): {
  source?: string;
  months?: string[];
  common_holdings?: string[];
  shared_stocks?: string[];
} | null {
  if (!doc) return null;
  if (doc.type === "factsBlock" && doc.attrs) {
    const attrs = doc.attrs;
    return {
      source: typeof attrs.source === "string" ? attrs.source : undefined,
      months: Array.isArray(attrs.months) ? attrs.months.filter((m): m is string => typeof m === "string") : undefined,
      common_holdings: Array.isArray(attrs.common_holdings)
        ? attrs.common_holdings.filter((v): v is string => typeof v === "string")
        : undefined,
      shared_stocks: Array.isArray(attrs.shared_stocks)
        ? attrs.shared_stocks.filter((s): s is string => typeof s === "string")
        : undefined,
    };
  }
  if (!doc.content) return null;
  for (const child of doc.content) {
    const found = findFactsAttrs(child);
    if (found) return found;
  }
  return null;
}

function findFundBlockAttrs(doc: EditorNode | undefined): Record<string, unknown> | null {
  if (!doc) return null;
  if (doc.type === "fundBlock" && doc.attrs) return doc.attrs;
  if (!doc.content) return null;
  for (const child of doc.content) {
    const found = findFundBlockAttrs(child);
    if (found) return found;
  }
  return null;
}

function countWords(doc: EditorNode | undefined): number {
  if (!doc) return 0;
  if (doc.text) return doc.text.trim().split(/\s+/).filter(Boolean).length;
  if (!doc.content) return 0;
  return doc.content.reduce((sum, child) => sum + countWords(child), 0);
}

export function NoteEditor({
  note,
  types,
  saveState,
  conflict,
  today,
  mentions = [],
  onChange,
  onType,
  onHistory,
  onTogglePin,
  onNoteReplace,
  onSaveSuggestionDraft,
  onDiscardDraft,
}: NoteEditorProps) {
  const [title, setTitle] = useState(note.title);
  const [wordCount, setWordCount] = useState(note.word_count);
  const [insertOpen, setInsertOpen] = useState(false);
  const [mentionOpen, setMentionOpen] = useState(false);
  const [myTake, setMyTake] = useState("");
  const [actionText, setActionText] = useState("");
  const [actionDone, setActionDone] = useState(false);
  const [savingDraft, setSavingDraft] = useState(false);
  const [draftError, setDraftError] = useState(false);

  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;

  useEffect(() => {
    setTitle(note.title);
    setWordCount(note.word_count);
    setMyTake("");
    setActionText("");
    setActionDone(false);
    setSavingDraft(false);
    setDraftError(false);
  }, [note.id, note.title, note.word_count, note.from_event_id]);

  const editor = useEditor({
    immediatelyRender: true,
    extensions: [
      StarterKit.configure({ heading: { levels: [1, 2, 3] }, link: { openOnClick: false } }),
      TaskList,
      TaskItem.configure({ nested: true }),
      Table.configure({ resizable: false }),
      TableRow,
      TableCell,
      TableHeader,
      Placeholder.configure({ placeholder: copy.myTakePlaceholder }),
      Mention,
      FundBlockNode,
      FactsBlockNode,
      AttachmentNode,
    ],
    content: note.body_json,
    editorProps: {
      attributes: {
        role: "textbox",
        "aria-label": copy.NEW_bodyLabel,
        "aria-multiline": "true",
      },
      handleDOMEvents: {
        keydown: (_view, event) => {
          if (event.key === "/") {
            setInsertOpen(true);
            return false;
          }
          if (event.key === "@") {
            setMentionOpen(true);
            return false;
          }
          if (event.key === "Escape") {
            setInsertOpen(false);
            setMentionOpen(false);
          }
          return false;
        },
        input: () => {
          if (editor) {
            const json = editor.getJSON() as EditorDoc;
            setWordCount(countWords(json));
            onChangeRef.current({ body_doc: json });
          }
          return false;
        },
      },
    },
    onUpdate: ({ editor: ed }) => {
      const json = ed.getJSON() as EditorDoc;
      setWordCount(countWords(json));
      onChangeRef.current({ body_doc: json });
    },
  }, [note.id]);

  const typeMeta = useMemo(() => resolveTypeMeta(note, types), [note, types]);
  const isReviewDue = Boolean(note.review_on && today && note.review_on <= today.slice(0, 10));
  const snapshotAttrs = note.snapshots ?? findFundBlockAttrs(note.body_json);
  const isSuggestionDraft = Boolean(note.from_event_id);
  const facts = isSuggestionDraft ? findFactsAttrs(note.body_json) : null;

  const handleSaveDraftClick = async () => {
    if (!onSaveSuggestionDraft || savingDraft) return;
    setSavingDraft(true);
    setDraftError(false);
    try {
      await onSaveSuggestionDraft({
        title,
        myTake,
        action: actionText,
        actionDone,
      });
    } catch {
      setDraftError(true);
    } finally {
      setSavingDraft(false);
    }
  };

  if (isSuggestionDraft) {
    return (
      <article className={styles.editorPane}>
        <div className={styles.editorHeader}>
          <div className={styles.editorHeaderLeft}>
            <button
              type="button"
              className={styles.typeSelectBtn}
              data-testid="mf-02-editor-type"
              data-clickable=""
              data-effect="open"
              style={{ color: typeMeta.color }}
              onClick={onType}
            >
              <span className={styles.typeDot} style={{ backgroundColor: typeMeta.color }} aria-hidden="true" />
              <span>{typeMeta.label}</span>
              <ChevronDown size={12} aria-hidden="true" />
            </button>
            <span data-testid="mf-02-draft-banner" className={styles.draftBadge}>
              {copy.draftFromSuggestion}
            </span>
          </div>
          <span className={styles.saveState}>{copy.draftUnsaved}</span>
        </div>

        <input
          type="text"
          className={styles.editorTitle}
          data-testid="mf-02-editor-title"
          aria-label={copy.title}
          value={title}
          onChange={(e) => {
            const next = e.target.value;
            setTitle(next);
            onChange({ title: next });
          }}
        />

        <NoteProperties note={note} />

        {facts && (
          <div data-testid="mf-02-facts" className={styles.factsCard}>
            <div className={styles.factsHeader}>
              <span className={styles.factsHeading}>
                <Sparkles size={14} aria-hidden="true" />
                <span>{copy.factsHeading}</span>
              </span>
              {facts.source && <span className={styles.factsSource}>{facts.source}</span>}
            </div>
            {facts.months && facts.common_holdings && (
              <table className={styles.factsTable}>
                <thead>
                  <tr>
                    <th>{copy.factsHeaders[0]}</th>
                    {facts.months.map((month) => (
                      <th key={month} className={styles.factsNum}>
                        {month}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>{copy.commonHoldings}</td>
                    {facts.common_holdings.map((val, idx) => (
                      <td key={`${facts.months?.[idx] ?? idx}`} className={styles.factsNum}>
                        {val}
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            )}
            {facts.shared_stocks && facts.shared_stocks.length > 0 && (
              <div className={styles.factsShared}>{copy.biggestShared}</div>
            )}
          </div>
        )}

        <h3 className={styles.draftSectionHeading}>{copy.myTake}</h3>
        <textarea
          className={styles.draftTextarea}
          aria-label={copy.myTake}
          placeholder={copy.myTakePlaceholder}
          value={myTake}
          onChange={(e) => setMyTake(e.target.value)}
        />

        <h3 className={styles.draftSectionHeading}>{copy.whatIllDo}</h3>
        <div className={styles.draftActionRow}>
          <input
            type="checkbox"
            className={styles.draftActionCheckbox}
            aria-label={copy.whatIllDo}
            checked={actionDone}
            onChange={(e) => setActionDone(e.target.checked)}
          />
          <input
            type="text"
            className={styles.draftActionInput}
            aria-label={copy.actionPlaceholder}
            placeholder={copy.actionPlaceholder}
            value={actionText}
            onChange={(e) => setActionText(e.target.value)}
          />
        </div>

        {draftError && (
          <div role="alert" className={styles.draftError}>
            {copy.NEW_saveError}
          </div>
        )}

        <div className={styles.draftActions}>
          <button
            type="button"
            data-testid="mf-02-draft-save"
            data-clickable=""
            data-effect="save-note"
            className={styles.primaryBtn}
            disabled={savingDraft}
            onClick={() => { void handleSaveDraftClick(); }}
          >
            {savingDraft ? copy.NEW_saving : copy.saveNote}
          </button>
          <button
            type="button"
            data-testid="mf-02-draft-discard"
            data-clickable=""
            data-effect="discard-draft"
            className={styles.ghostBtn}
            onClick={onDiscardDraft}
          >
            {copy.discardDraft}
          </button>
        </div>
      </article>
    );
  }

  const saveLabel =
    saveState === "saving" || saveState === "pending"
      ? copy.NEW_saving
      : saveState === "saved"
        ? copy.saved
        : "";

  const handleInsertSelect = (key: string) => {
    setInsertOpen(false);
    if (!editor) return;
    if (key === "taskList") editor.chain().focus().toggleTaskList().run();
    else if (key === "table") editor.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run();
    else if (key === "blockquote") editor.chain().focus().toggleBlockquote().run();
    else if (key === "bulletList") editor.chain().focus().toggleBulletList().run();
    else if (key === "mention") setMentionOpen(true);
  };

  const handleMentionSelect = (item: MentionItem) => {
    setMentionOpen(false);
    editor?.chain().focus().insertContent({ type: "mention", attrs: { id: item.target_id, label: item.label } }).run();
  };

  return (
    <article className={styles.editorPane}>
      <div className={styles.editorHeader}>
        <div className={styles.editorHeaderLeft}>
          <button
            type="button"
            className={styles.typeSelectBtn}
            data-testid="mf-02-editor-type"
            data-clickable=""
            data-effect="open"
            style={{ color: typeMeta.color }}
            onClick={onType}
          >
            <span className={styles.typeDot} style={{ backgroundColor: typeMeta.color }} aria-hidden="true" />
            <span>{typeMeta.label}</span>
            <ChevronDown size={12} aria-hidden="true" />
          </button>
          <span className={styles.saveState} data-testid="mf-02-save-state">
            {saveState === "saved" && <Check size={13} aria-hidden="true" />}
            <span>{saveLabel}</span>
          </span>
        </div>

        <div className={styles.editorActions}>
          <button
            type="button"
            className={`${styles.iconBtn} ${note.pinned ? styles.iconBtnActive : ""}`}
            data-testid="mf-02-pin"
            data-clickable=""
            data-effect="toggle"
            aria-label={copy.pinned}
            aria-pressed={note.pinned}
            onClick={onTogglePin}
          >
            <Pin size={16} aria-hidden="true" />
          </button>
          <button
            type="button"
            className={styles.iconBtn}
            data-testid="mf-02-review-bell"
            data-clickable=""
            data-effect="open"
            aria-label={copy.reviewOn}
          >
            <Bell size={16} aria-hidden="true" />
          </button>
          <button
            type="button"
            className={styles.iconBtn}
            data-testid="mf-02-history"
            data-clickable=""
            data-effect="open"
            aria-label={copy.versionHistory}
            onClick={onHistory}
          >
            <History size={16} aria-hidden="true" />
          </button>
          <button
            type="button"
            className={styles.iconBtn}
            data-testid="mf-02-download"
            data-clickable=""
            data-effect="export"
            aria-label={copy.NEW_downloadPdf}
          >
            <Download size={16} aria-hidden="true" />
          </button>
          <button
            type="button"
            className={styles.iconBtn}
            data-testid="mf-02-more"
            data-clickable=""
            data-effect="open"
            aria-label={copy.manage}
          >
            <MoreHorizontal size={16} aria-hidden="true" />
          </button>
        </div>
      </div>

      {(saveState === "conflict" || saveState === "offline" || saveState === "error") && (
        <div className={styles.statusBanner} role="alert">
          <span>
            {saveState === "conflict"
              ? copy.NEW_conflict
              : saveState === "offline"
                ? copy.NEW_offline
                : copy.NEW_saveError}
          </span>
          {conflict && <span className={styles.navCount}>{`v${conflict.version}`}</span>}
        </div>
      )}

      {isReviewDue && (
        <ReviewBanner
          note={note}
          onChange={(updated) => onNoteReplace?.(updated)}
        />
      )}

      <input
        type="text"
        className={styles.editorTitle}
        data-testid="mf-02-editor-title"
        aria-label={copy.title}
        value={title}
        onChange={(e) => {
          const next = e.target.value;
          setTitle(next);
          onChange({ title: next });
        }}
      />

      <NoteProperties note={note} />

      <EditorToolbar
        editor={editor}
        onOpenMention={() => setMentionOpen((prev) => !prev)}
      />

      <div className={styles.editorBodyWrap}>
        <EditorContent editor={editor} className={styles.editorContent} />
        {snapshotAttrs && <SnapshotCard attrs={snapshotAttrs} />}
        {insertOpen && (
          <InsertMenu
            onSelect={handleInsertSelect}
            onClose={() => setInsertOpen(false)}
          />
        )}
        {mentionOpen && (
          <div className={styles.mentionPopover} data-testid="mf-02-mention-list" role="listbox">
            {mentions.map((item) => (
              <button
                key={`${item.kind}:${item.target_id}`}
                type="button"
                role="option"
                aria-selected={false}
                className={styles.typeOption}
                data-clickable=""
                data-effect="insert"
                onClick={() => handleMentionSelect(item)}
              >
                {item.label}
              </button>
            ))}
          </div>
        )}
      </div>

      <footer className={styles.editorFooter} data-testid="mf-02-footer">
        <span>
          {copy.editedTimes(note.version)}{" "}
          <button
            type="button"
            className={styles.linkBtn}
            data-clickable=""
            data-effect="open"
            onClick={onHistory}
          >
            {copy.viewHistory}
          </button>
        </span>
        <span>{copy.footer(wordCount)}</span>
      </footer>
    </article>
  );
}
