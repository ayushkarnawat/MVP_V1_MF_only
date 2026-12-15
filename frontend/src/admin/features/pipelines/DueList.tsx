import { DataTable } from "../../ui/DataTable";
import type { DueRow } from "./pipelinesApi";
import { pipelinesCopy as copy } from "./pipelinesCopy";

export interface DueListProps {
  rows: DueRow[];
}

function statusChipClass(status: string): string {
  if (status === "Late") return "ufa-chip ufa-chip-neg";
  if (status === "Due") return "ufa-chip ufa-chip-warn";
  return "ufa-chip ufa-chip-muted";
}

export function DueList({ rows }: DueListProps) {
  const tableRows = rows.map((row) => [
    <strong>{row.fund_house}</strong>,
    row.what,
    row.usual_day,
    <span className={statusChipClass(row.status)}>{row.status}</span>,
    row.last_done,
    <div>
      <a
        className="ufa-pl-lnk"
        href={row.source_url}
        target="_blank"
        rel="noreferrer"
      >
        {copy.openPage}
      </a>
      {row.note ? <span className="ufa-pl-note">{row.note}</span> : null}
    </div>,
  ]);

  return (
    <DataTable
      compact
      heads={[...copy.headers]}
      rows={tableRows}
      rowTestIds={rows.map(() => "mf-ad-pipelines-due-row")}
    />
  );
}
