import { useState } from "react";
import { MIRA_COPY } from "../copy";
import type { Lang, Row } from "../types";

export interface CheckTableProps {
  head?: string[];
  rows: Row[];
  language?: Lang;
  staticMode?: boolean;
  onConfirmCell?: (rowIndex: number, newValue: string) => void;
  onConfirmAll?: (rows: Row[]) => void;
  confirmLabel?: string;
}

export function CheckTable({
  head,
  rows,
  language = "en",
  staticMode = false,
  onConfirmCell,
  onConfirmAll,
  confirmLabel,
}: CheckTableProps) {
  const copy = MIRA_COPY[language];
  const [editingRow, setEditingRow] = useState<number | null>(null);
  const [draft, setDraft] = useState("");
  const [confirmedRows, setConfirmedRows] = useState<Record<number, string>>({});

  const hasUnclear = rows.some((r, idx) => r.warn && confirmedRows[idx] === undefined);

  if (staticMode) {
    return (
      <div className="mira-tb">
        {head && (
          <div className="mira-h">
            {head.map((h, i) => (
              <span key={i}>{h}</span>
            ))}
          </div>
        )}
        {rows.map((r, i) => (
          <div key={i} className={r.warn ? "mira-w" : undefined}>
            <span>{r.label}</span>
            {(r.cells ?? []).map((cell, j) => (
              <span key={j} className={r.warn && j === 0 ? "mira-ed" : undefined}>
                {cell}
              </span>
            ))}
          </div>
        ))}
      </div>
    );
  }

  const commitCell = (rowIndex: number, val: string) => {
    const trimmed = val.trim();
    if (!trimmed) return;
    setConfirmedRows(prev => ({ ...prev, [rowIndex]: trimmed }));
    setEditingRow(null);
    onConfirmCell?.(rowIndex, trimmed);
  };

  return (
    <>
      <div className="mira-tb">
        {head && (
          <div className="mira-h">
            {head.map((h, i) => (
              <span key={i}>{h}</span>
            ))}
          </div>
        )}
        {rows.map((r, i) => {
          const isUnclear = Boolean(r.warn) && confirmedRows[i] === undefined;
          const cells = r.cells ?? [];
          return (
            <div key={i} className={isUnclear ? "mira-w" : undefined}>
              <span>{r.label}</span>
              {cells.map((cell, j) => {
                const isTarget = Boolean(r.warn) && j === 0;
                const displayValue = isTarget && confirmedRows[i] !== undefined ? confirmedRows[i] : cell;
                if (isTarget && editingRow === i) {
                  return (
                    <span key={j} className="mira-ed">
                      <form
                        onSubmit={e => {
                          e.preventDefault();
                          commitCell(i, draft);
                        }}
                      >
                        <input
                          aria-label={`${r.label} ${head?.[j + 1] ?? ""}`.trim()}
                          value={draft}
                          autoFocus
                          onChange={e => setDraft(e.target.value)}
                        />
                        <button type="submit" className="mira-pl">
                          {copy.confirmCell}
                        </button>
                      </form>
                    </span>
                  );
                }
                if (isTarget) {
                  return (
                    <span key={j} className="mira-ed">
                      <button
                        type="button"
                        onClick={() => {
                          setEditingRow(i);
                          setDraft(displayValue);
                        }}
                      >
                        {displayValue}
                      </button>
                    </span>
                  );
                }
                return <span key={j}>{displayValue}</span>;
              })}
            </div>
          );
        })}
      </div>
      {onConfirmAll && (
        <div className="mira-foot">
          <button
            type="button"
            className="mira-pl mira-s"
            disabled={hasUnclear}
            onClick={() => {
              const updated = rows.map((r, idx) =>
                r.warn && confirmedRows[idx] !== undefined
                  ? {
                      ...r,
                      warn: false,
                      cells: [confirmedRows[idx], ...(r.cells?.slice(1) ?? [])],
                    }
                  : r,
              );
              onConfirmAll(updated);
            }}
          >
            {confirmLabel ?? copy.yesSave}
          </button>
        </div>
      )}
    </>
  );
}
