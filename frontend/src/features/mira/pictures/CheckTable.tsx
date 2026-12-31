import { useState } from "react";
import { MIRA_COPY } from "../copy";
import type { Lang, OpenCell, Row } from "../types";

export function openCellsForRow(r: Row): OpenCell[] {
  if (r.open_cells != null) return r.open_cells;
  if ((r.cells?.length ?? 0) === 1 && r.field) return [{ cell: 0, field: r.field }];
  return [];
}

export interface CheckTableProps {
  head?: string[];
  rows: Row[];
  language?: Lang;
  staticMode?: boolean;
  onConfirmCell?: (rowIndex: number, cellIndex: number, newValue: string) => boolean | void | Promise<boolean | void>;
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
  const [editingCell, setEditingCell] = useState<{ row: number; cell: number } | null>(null);
  const [draft, setDraft] = useState("");
  const [confirmedCells, setConfirmedCells] = useState<Record<string, string>>({});

  const hasUnclear = rows.some((r, idx) =>
    r.warn && openCellsForRow(r).some(c => confirmedCells[`${idx}:${c.cell}`] === undefined),
  );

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
        {rows.map((r, i) => {
          const openSet = new Set(openCellsForRow(r).map(c => c.cell));
          return (
            <div key={i} className={r.warn ? "mira-w" : undefined}>
              <span>{r.label}</span>
              {(r.cells ?? []).map((cell, j) => (
                <span key={j} className={r.warn && openSet.has(j) ? "mira-ed" : undefined}>
                  {cell}
                </span>
              ))}
            </div>
          );
        })}
      </div>
    );
  }

  const commitCell = async (rowIndex: number, cellIndex: number, val: string) => {
    const trimmed = val.trim();
    if (!trimmed) return;
    const accepted = await onConfirmCell?.(rowIndex, cellIndex, trimmed);
    if (accepted === false) return;
    setConfirmedCells(prev => ({ ...prev, [`${rowIndex}:${cellIndex}`]: trimmed }));
    setEditingCell(null);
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
          const openCells = openCellsForRow(r);
          const openSet = new Set(openCells.map(c => c.cell));
          const isUnclear = Boolean(r.warn) && openCells.some(c => confirmedCells[`${i}:${c.cell}`] === undefined);
          const cells = r.cells ?? [];
          return (
            <div key={i} className={isUnclear ? "mira-w" : undefined}>
              <span>{r.label}</span>
              {cells.map((cell, j) => {
                const isTarget = Boolean(r.warn) && openSet.has(j);
                const cellKey = `${i}:${j}`;
                const displayValue = isTarget && confirmedCells[cellKey] !== undefined ? confirmedCells[cellKey] : cell;
                if (isTarget && editingCell?.row === i && editingCell.cell === j) {
                  return (
                    <span key={j} className="mira-ed">
                      <form
                        onSubmit={e => {
                          e.preventDefault();
                          void commitCell(i, j, draft);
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
                          setEditingCell({ row: i, cell: j });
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
              const updated = rows.map((r, idx) => {
                const nextCells = (r.cells ?? []).map((cell, j) => confirmedCells[`${idx}:${j}`] ?? cell);
                const allDone = openCellsForRow(r).every(c => confirmedCells[`${idx}:${c.cell}`] !== undefined);
                return r.warn && allDone
                  ? { ...r, warn: false, cells: nextCells }
                  : r;
              });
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
