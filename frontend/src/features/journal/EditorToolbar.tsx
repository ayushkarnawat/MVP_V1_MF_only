import type { Editor } from "@tiptap/react";
import { AtSign, Camera, CheckSquare, Link2, List, Quote, Table } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import styles from "./journal.module.css";

export interface EditorToolbarProps {
  editor: Editor | null;
  onInsertSnapshot?: () => void;
  onOpenMention?: () => void;
}

export function EditorToolbar({ editor, onInsertSnapshot, onOpenMention }: EditorToolbarProps) {
  return (
    <div className={styles.toolbar} data-testid="mf-02-toolbar" role="toolbar" aria-label={copy.NEW_bodyLabel}>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("heading", { level: 1 }) ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label={copy.toolbarH1}
        onClick={() => editor?.chain().focus().toggleHeading({ level: 1 }).run()}
      >
        <strong style={{ fontSize: "13px" }}>{copy.toolbarH1}</strong>
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("heading", { level: 2 }) ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label={copy.toolbarH2}
        onClick={() => editor?.chain().focus().toggleHeading({ level: 2 }).run()}
      >
        <strong style={{ fontSize: "12px" }}>{copy.toolbarH2}</strong>
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("bold") ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label={copy.toolbarBold}
        onClick={() => editor?.chain().focus().toggleBold().run()}
      >
        <strong>{copy.toolbarBold}</strong>
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("italic") ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label={copy.toolbarItalic}
        onClick={() => editor?.chain().focus().toggleItalic().run()}
      >
        <em style={{ fontFamily: "serif" }}>{copy.toolbarItalic}</em>
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("underline") ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label={copy.toolbarUnderline}
        onClick={() => editor?.chain().focus().toggleUnderline().run()}
      >
        <u>{copy.toolbarUnderline}</u>
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("bulletList") ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label="Bullet list"
        onClick={() => editor?.chain().focus().toggleBulletList().run()}
      >
        <List size={16} aria-hidden="true" />
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("orderedList") ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label={copy.toolbarOrdered}
        onClick={() => editor?.chain().focus().toggleOrderedList().run()}
      >
        <strong style={{ fontSize: "12.5px" }}>{copy.toolbarOrdered}</strong>
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("taskList") ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label="Checklist"
        onClick={() => editor?.chain().focus().toggleTaskList().run()}
      >
        <CheckSquare size={16} aria-hidden="true" />
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("blockquote") ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label="Quote"
        onClick={() => editor?.chain().focus().toggleBlockquote().run()}
      >
        <Quote size={16} aria-hidden="true" />
      </button>
      <button
        type="button"
        className={`${styles.toolbarBtn} ${editor?.isActive("link") ? styles.toolbarBtnActive : ""}`}
        data-clickable=""
        data-effect="format"
        aria-label="Link"
        onClick={() => editor?.chain().focus().run()}
      >
        <Link2 size={16} aria-hidden="true" />
      </button>
      <button
        type="button"
        className={styles.toolbarBtn}
        data-clickable=""
        data-effect="format"
        aria-label="Table"
        onClick={() => editor?.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run()}
      >
        <Table size={16} aria-hidden="true" />
      </button>
      <button
        type="button"
        className={styles.toolbarBtn}
        data-clickable=""
        data-effect="insert"
        aria-label="Mention"
        onClick={onOpenMention}
      >
        <AtSign size={16} aria-hidden="true" />
      </button>
      <span className={styles.toolbarSep} aria-hidden="true" />
      <button
        type="button"
        className={styles.snapshotInsertBtn}
        data-clickable=""
        data-effect="insert"
        onClick={onInsertSnapshot}
      >
        <Camera size={15} aria-hidden="true" />
        <span>{copy.fundSnapshot}</span>
      </button>
    </div>
  );
}
