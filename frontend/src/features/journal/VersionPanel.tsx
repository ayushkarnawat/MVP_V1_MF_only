import { useEffect, useMemo, useState } from "react";
import { X } from "lucide-react";
import { journalCopy as copy } from "./journalCopy";
import type { EditorNode, JournalNote, NoteVersion } from "./types";
import styles from "./journal.module.css";

export interface VersionPanelProps {
  note: JournalNote;
  versions: NoteVersion[];
  onRestore: (version: number, expectedVersion: number) => void;
  onClose: () => void;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatVersionDate(savedAt: string, currentUpdatedAt: string): string {
  const datePart = savedAt.slice(0, 10);
  const timePart = savedAt.slice(11, 16);
  if (datePart === currentUpdatedAt.slice(0, 10)) {
    return copy.todayAt(timePart);
  }
  const [y, m, d] = datePart.split("-");
  const month = MONTHS[Number(m) - 1] ?? "";
  return `${d} ${month} ${y}, ${timePart}`;
}

function formatDayMonthUpper(savedAt: string): string {
  const [, m, d] = savedAt.slice(0, 10).split("-");
  const month = (MONTHS[Number(m) - 1] ?? "").toUpperCase();
  return `${d} ${month}`;
}

function extractText(node: EditorNode | undefined): string {
  if (!node) return "";
  if (node.text) return node.text;
  if (!node.content) return "";
  return node.content.map(extractText).join(" ").replace(/\s+/g, " ").trim();
}

interface DiffSegment {
  kind: "same" | "del" | "ins";
  text: string;
}

function diffWords(oldText: string, newText: string): DiffSegment[] {
  const a = oldText ? oldText.split(/\s+/) : [];
  const b = newText ? newText.split(/\s+/) : [];
  const m = a.length;
  const n = b.length;
  const dp: number[][] = Array.from({ length: m + 1 }, () => Array<number>(n + 1).fill(0));
  for (let i = m - 1; i >= 0; i--) {
    for (let j = n - 1; j >= 0; j--) {
      dp[i][j] = a[i] === b[j] ? 1 + dp[i + 1][j + 1] : Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }
  const segments: DiffSegment[] = [];
  let i = 0;
  let j = 0;
  while (i < m && j < n) {
    if (a[i] === b[j]) {
      segments.push({ kind: "same", text: a[i] });
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      segments.push({ kind: "del", text: a[i] });
      i++;
    } else {
      segments.push({ kind: "ins", text: b[j] });
      j++;
    }
  }
  while (i < m) {
    segments.push({ kind: "del", text: a[i++] });
  }
  while (j < n) {
    segments.push({ kind: "ins", text: b[j++] });
  }
  return segments;
}

export function VersionPanel({ note, versions, onRestore, onClose }: VersionPanelProps) {
  const [selectedVersionNum, setSelectedVersionNum] = useState<number>(
    () => versions[1]?.version ?? versions[0]?.version ?? note.version,
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const selected = versions.find((v) => v.version === selectedVersionNum) ?? versions[0];
  const segments = useMemo(() => {
    if (!selected) return [];
    return diffWords(extractText(selected.body_json), extractText(note.body_json));
  }, [selected, note.body_json]);

  return (
    <aside className={styles.versionPanel} aria-label={copy.versionHistory}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <h3 style={{ margin: 0, fontSize: "15px", fontWeight: 600 }}>{copy.versionHistory}</h3>
        <button
          type="button"
          className={styles.iconBtn}
          aria-label={copy.cancel}
          data-clickable=""
          data-effect="close"
          onClick={onClose}
        >
          <X size={16} aria-hidden="true" />
        </button>
      </div>
      {versions.map((v) => {
        const active = selected?.version === v.version;
        return (
          <button
            key={v.version}
            type="button"
            data-testid="mf-02-version-row"
            data-clickable=""
            data-effect="select"
            className={`${styles.versionRow} ${active ? styles.versionRowSelected : ""}`}
            onClick={() => setSelectedVersionNum(v.version)}
          >
            <div style={{ fontSize: "12.5px", fontWeight: 600 }}>{formatVersionDate(v.saved_at, note.updated_at)}</div>
            {v.label && <div className={styles.navCount}>{v.label}</div>}
          </button>
        );
      })}
      {selected && (
        <div data-testid="mf-02-version-diff">
          <div className={styles.navSectionLabel} style={{ margin: "4px 0 0" }}>
            {copy.versionChanges(formatDayMonthUpper(selected.saved_at))}
          </div>
          <div className={styles.diffBox}>
            {segments.map((seg, idx) => {
              const spacer = idx > 0 ? " " : "";
              if (seg.kind === "del") {
                return (
                  <span key={idx}>
                    {spacer}
                    <del className={styles.diffDel}>{seg.text}</del>
                  </span>
                );
              }
              if (seg.kind === "ins") {
                return (
                  <span key={idx}>
                    {spacer}
                    <ins className={styles.diffIns}>{seg.text}</ins>
                  </span>
                );
              }
              return <span key={idx}>{spacer}{seg.text}</span>;
            })}
          </div>
        </div>
      )}
      {selected && (
        <div style={{ display: "flex", justifyContent: "flex-end", marginTop: "auto" }}>
          <button
            type="button"
            className={styles.secondaryBtn}
            data-testid="mf-02-version-restore"
            data-clickable=""
            data-effect="restore"
            onClick={() => onRestore(selected.version, note.version)}
          >
            {copy.restoreVersion}
          </button>
        </div>
      )}
    </aside>
  );
}
