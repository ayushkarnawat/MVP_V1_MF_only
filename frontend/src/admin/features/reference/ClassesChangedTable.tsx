import type { ClassChangedRow, FundClassSnapshot } from "./debtTypes";
import { referenceCopy as copy } from "./referenceCopy";
import "./referencePage.css";

export interface ClassesChangedTableProps {
  rows: ClassChangedRow[];
  loading?: boolean;
}

function formatSnapshot(snapshot: FundClassSnapshot): string {
  return [
    snapshot.asset_class,
    snapshot.debt_type,
    snapshot.tax_class,
    snapshot.source,
  ]
    .filter((part): part is string => Boolean(part))
    .join(" · ");
}

export function ClassesChangedTable({
  rows,
  loading = false,
}: ClassesChangedTableProps) {
  return (
    <div className="ufa-card ufa-table-card is-compact">
      <div className="ufa-ref-panel-head">
        <h2 className="ufa-ref-h3">{copy.debtClassesTitle}</h2>
      </div>
      {loading && rows.length === 0 ? (
        <div className="ufa-table-scroll" aria-busy="true" />
      ) : rows.length === 0 ? (
        <div className="ufa-ref-empty">{copy.NEW_empty}</div>
      ) : (
        <div className="ufa-table-scroll">
          <table className="ufa-table">
            <thead>
              <tr>
                {copy.debtHeaders.map((head) => (
                  <th key={head} scope="col">
                    {head}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.scheme_id} data-testid="debt-admin-classes-row">
                  <td>
                    <strong>{row.name}</strong>
                  </td>
                  <td>
                    <span className="ufa-ref-xs-mu">{row.heading ?? ""}</span>
                  </td>
                  <td>{formatSnapshot(row.before)}</td>
                  <td>{formatSnapshot(row.now)}</td>
                  <td>{row.seen_on}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="ufa-ref-note">{copy.debtOverrideNote}</div>
    </div>
  );
}
