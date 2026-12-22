import { u5aCopy } from "./panel/copy/U5a";
import type { Intake } from "./panel/types";
import "./intake.css";

interface IntakeHistoryProps {
  rows: Intake[];
  today: string;
  onOpen: (intake: Intake) => void;
  onRemove: (intake: Intake) => void;
}

const RESULT_CLASS = {
  ok: "amc-o-ok",
  warn: "amc-o-w",
  muted: "amc-o-m",
} as const;

export function IntakeHistory({ rows, today, onOpen, onRemove }: IntakeHistoryProps) {
  return (
    <div>
      <div className="amc-history-sub">{u5aCopy.historySubtitle}</div>
      <div className="amc-card">
        <table className="amc-table amc-history-table">
          <thead>
            <tr>
              {u5aCopy.historyHeaders.map(header => (
                <th key={header} scope="col">
                  {header}
                </th>
              ))}
              <th scope="col" aria-label={u5aCopy.historyActionsLabel} />
            </tr>
          </thead>
          <tbody>
            {rows.map(row => {
              const timestamp = row.removed_at ?? row.saved_at ?? row.created_at;
              const result = u5aCopy.historyResult(row);
              return (
                <tr key={row.id} data-testid="amc-history-row">
                  <td className="amc-sm amc-mu">{u5aCopy.historyTime(timestamp, today)}</td>
                  <td className="amc-b6">{u5aCopy.historyHouse(row)}</td>
                  <td className="amc-sm">{u5aCopy.historyFiles(row)}</td>
                  <td className="amc-sm">{u5aCopy.sourceLabel(row.source)}</td>
                  <td>
                    <span className={`amc-oc ${RESULT_CLASS[result.tone]}`}>{result.label}</span>
                  </td>
                  <td className="amc-r">
                    {row.status === "saved" ? (
                      <button
                        type="button"
                        className="amc-btn amc-btn-o amc-btn-s"
                        data-testid="amc-remove"
                        data-clickable=""
                        data-effect="open-remove-dialog"
                        onClick={() => onRemove(row)}
                      >
                        {u5aCopy.removeButton}
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="amc-btn amc-btn-o amc-btn-s"
                        data-clickable=""
                        data-effect="open-intake"
                        onClick={() => onOpen(row)}
                      >
                        {u5aCopy.openButton}
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
