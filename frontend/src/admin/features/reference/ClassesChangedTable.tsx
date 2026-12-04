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
    <div className="ad-card ad-table-card is-compact">
      <div className="ad-ref-panel-head">
        <h2 className="ad-ref-h3">{copy.debtClassesTitle}</h2>
      </div>
      {loading && rows.length === 0 ? (
        <div className="ad-table-scroll" aria-busy="true" />
      ) : rows.length === 0 ? (
        <div className="ad-ref-empty">{copy.NEW_empty}</div>
      ) : (
        <div className="ad-table-scroll">
          <table className="ad-table">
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
                    <span className="ad-ref-xs-mu">{row.heading ?? ""}</span>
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
      <div className="ad-ref-note">{copy.debtOverrideNote}</div>
    </div>
  );
}
