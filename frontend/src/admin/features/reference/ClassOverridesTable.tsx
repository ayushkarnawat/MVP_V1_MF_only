import type { ClassOverrideRow } from "./debtTypes";
import { referenceCopy as copy } from "./referenceCopy";
import "./referencePage.css";

export interface ClassOverridesTableProps {
  rows: ClassOverrideRow[];
  loading?: boolean;
}

export function ClassOverridesTable({
  rows,
  loading = false,
}: ClassOverridesTableProps) {
  return (
    <div className="ufa-card">
      {loading && rows.length === 0 ? (
        <div className="ufa-table-scroll" aria-busy="true" />
      ) : rows.length === 0 ? (
        <div className="ufa-ref-empty">{copy.NEW_empty}</div>
      ) : (
        <div>
          {rows.map((row) => (
            <div key={row.id} className="ufa-ref-panel-head">
              <div>
                <strong>{row.name}</strong>
                <div className="ufa-ref-xs-mu">{row.value}</div>
                {row.reason ? (
                  <div className="ufa-ref-xs-mu">{row.reason}</div>
                ) : null}
              </div>
              <div className="ufa-ref-xs-mu">
                {row.effective_from} · {row.approved_by}
              </div>
            </div>
          ))}
        </div>
      )}
      <div className="ufa-ref-note">{copy.debtOverrideNote}</div>
    </div>
  );
}
