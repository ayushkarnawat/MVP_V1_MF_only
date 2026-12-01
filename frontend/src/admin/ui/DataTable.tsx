import type { ReactNode } from "react";
import "./adminUi.css";

export interface DataTableProps {
  heads: ReactNode[];
  rows: ReactNode[][];
  csvHref?: string;
  csvLabel?: string;
  compact?: boolean;
  empty?: ReactNode;
  rowTestIds?: string[];
  testId?: string;
}

export function DataTable({
  heads,
  rows,
  csvHref,
  csvLabel = "Export CSV",
  compact = false,
  empty,
  rowTestIds,
  testId,
}: DataTableProps) {
  return (
    <div
      className={`ad-card ad-table-card${compact ? " is-compact" : ""}`}
      data-testid={testId}
    >
      {csvHref ? (
        <div className="ad-table-bar">
          <a className="ad-btn ad-btn-o ad-btn-s" href={csvHref}>
            {csvLabel}
          </a>
        </div>
      ) : null}
      {rows.length === 0 && empty ? (
        empty
      ) : (
        <div className="ad-table-scroll">
          <table className="ad-table">
            <thead>
              <tr>
                {heads.map((head, index) => (
                  <th key={index}>{head}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((cells, rowIndex) => (
                <tr key={rowIndex} data-testid={rowTestIds?.[rowIndex]}>
                  {cells.map((cell, cellIndex) => (
                    <td key={cellIndex}>{cell}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
