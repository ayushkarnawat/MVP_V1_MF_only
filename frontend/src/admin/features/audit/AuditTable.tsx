import type { AdminRole, AuditRow } from "../../lib/adminTypes";
import { formatStamp } from "../../lib/istTime";
import { auditCopy } from "./auditCopy";

interface AuditTableProps {
  rows: AuditRow[] | null;
  loading: boolean;
}

function roleChipClass(role: AdminRole): string {
  switch (role) {
    case "owner":
      return "mf-ad-audit-chip mf-ad-audit-chip-pos";
    case "ops":
      return "mf-ad-audit-chip mf-ad-audit-chip-info";
    case "reviewer":
      return "mf-ad-audit-chip mf-ad-audit-chip-warn";
    case "support":
    default:
      return "mf-ad-audit-chip mf-ad-audit-chip-muted";
  }
}

export function AuditTable({ rows, loading }: AuditTableProps) {
  if (loading || rows === null) {
    return (
      <div className="mf-ad-audit-card">
        <div className="mf-ad-audit-state">{auditCopy.NEW_loading}</div>
      </div>
    );
  }

  if (rows.length === 0) {
    return (
      <div className="mf-ad-audit-card">
        <div className="mf-ad-audit-state">{auditCopy.NEW_empty}</div>
      </div>
    );
  }

  return (
    <div className="mf-ad-audit-card">
      <table data-testid="mf-ad-audit-table" className="mf-ad-audit-table">
        <thead>
          <tr>
            {auditCopy.headers.map(head => (
              <th key={head} scope="col">
                {head}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.id} data-testid="mf-ad-audit-row">
              <td>{formatStamp(row.at)}</td>
              <td>
                <span className="mf-ad-audit-who">
                  <span>{row.who}</span>
                  {row.role !== null && (
                    <span className={roleChipClass(row.role)}>{auditCopy.roles[row.role]}</span>
                  )}
                </span>
              </td>
              <td>{row.module}</td>
              <td>
                <span className="mf-ad-audit-mono">{row.action_text}</span>
              </td>
              <td>{row.before_after}</td>
              <td className="mf-ad-audit-reason">{row.reason}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
