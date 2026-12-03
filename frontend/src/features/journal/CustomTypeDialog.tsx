import { useId, useState } from "react";
import { Modal } from "../../components/Modal";
import { journalCopy as copy } from "./journalCopy";
import type { CustomTypeIn, PaletteKey } from "./types";
import styles from "./journal.module.css";

export interface CustomTypeDialogProps {
  isOpen?: boolean;
  onCreate: (input: CustomTypeIn) => void;
  onClose: () => void;
}

const PALETTE_OPTIONS: Array<{ key: PaletteKey; cssVar: string }> = [
  { key: "violet", cssVar: "var(--c5)" },
  { key: "sky", cssVar: "var(--c3)" },
  { key: "amber", cssVar: "var(--c6)" },
  { key: "pink", cssVar: "var(--c7)" },
  { key: "teal", cssVar: "var(--c2)" },
  { key: "slate", cssVar: "var(--ui-text-muted)" },
];

export function CustomTypeDialog({ isOpen = true, onCreate, onClose }: CustomTypeDialogProps) {
  const [name, setName] = useState("");
  const [colour, setColour] = useState<PaletteKey>("violet");
  const [headingsText, setHeadingsText] = useState("");
  const nameId = useId();
  const headingsId = useId();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    const headings = headingsText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean);
    onCreate({ name: trimmed, colour, headings });
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={copy.customTypeTitle}>
      <form
        data-testid="mf-02-type-dialog"
        role="dialog"
        aria-label={copy.customTypeTitle}
        className={styles.dialogForm}
        onSubmit={handleSubmit}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            e.stopPropagation();
            onClose();
          }
        }}
      >
        <p className={styles.navCount} style={{ fontSize: "13px", margin: 0 }}>{copy.customTypeBody}</p>
        <div>
          <label htmlFor={nameId} className={styles.fieldLabel}>{copy.name}</label>
          <input
            id={nameId}
            type="text"
            className={styles.fieldInput}
            data-testid="mf-02-type-name"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>
        <div>
          <div className={styles.fieldLabel}>{copy.colour}</div>
          <div className={styles.colourRow} data-testid="mf-02-type-colour">
            {PALETTE_OPTIONS.map((opt) => (
              <button
                key={opt.key}
                type="button"
                aria-label={opt.key}
                aria-pressed={colour === opt.key}
                data-colour={opt.key}
                data-clickable=""
                data-effect="select"
                className={`${styles.colourSwatch} ${colour === opt.key ? styles.colourSwatchSelected : ""}`}
                style={{ backgroundColor: opt.cssVar }}
                onClick={() => setColour(opt.key)}
              />
            ))}
          </div>
        </div>
        <div>
          <label htmlFor={headingsId} className={styles.fieldLabel}>
            {copy.headings} <span className={styles.navCount}>{copy.optional}</span>
          </label>
          <textarea
            id={headingsId}
            className={styles.fieldTextarea}
            data-testid="mf-02-type-headings"
            value={headingsText}
            onChange={(e) => setHeadingsText(e.target.value)}
          />
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px" }}>
          <button
            type="button"
            className={styles.ghostBtn}
            data-clickable=""
            data-effect="close"
            onClick={onClose}
          >
            {copy.cancel}
          </button>
          <button
            type="submit"
            className={styles.primaryBtn}
            data-testid="mf-02-type-create"
            data-clickable=""
            data-effect="create"
          >
            {copy.createType}
          </button>
        </div>
      </form>
    </Modal>
  );
}
