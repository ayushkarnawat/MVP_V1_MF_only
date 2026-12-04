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
    <div className="ad-card">
      {loading && rows.length === 0 ? (
        <div className="ad-table-scroll" aria-busy="true" />
      ) : rows.length === 0 ? (
        <div className="ad-ref-empty">{copy.NEW_empty}</div>
      ) : (
        <div>
          {rows.map((row) => (
            <div key={row.id} className="ad-ref-panel-head">
              <div>
                <strong>{row.name}</strong>
                <div className="ad-ref-xs-mu">{row.value}</div>
                {row.reason ? (
                  <div className="ad-ref-xs-mu">{row.reason}</div>
                ) : null}
              </div>
              <div className="ad-ref-xs-mu">
                {row.effective_from} · {row.approved_by}
              </div>
            </div>
          ))}
        </div>
      )}
      <div className="ad-ref-note">{copy.debtOverrideNote}</div>
    </div>
  );
}
