import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import type { IntakePreview } from "./pipelinesApi";
import { pipelinesCopy as copy } from "./pipelinesCopy";

export interface DryRunPanelProps {
  data: IntakePreview;
  canRun: boolean;
  onOpenChoose: () => void;
}

function changeCell(change: string) {
  if (change === "Manager changed") {
    return <span className="ufa-chip ufa-chip-warn">{change}</span>;
  }
  if (change === "New scheme") {
    return <span className="ufa-chip ufa-chip-info">{change}</span>;
  }
  return <span className="ufa-pl-same">{change}</span>;
}

export function DryRunPanel({ data, canRun, onOpenChoose }: DryRunPanelProps) {
  const tiles: KpiTileItem[] = [
    {
      key: "schemes",
      label: copy.tileLabels[0],
      value: data.counts.schemes,
      tone: "neutral",
      note: copy.tileNotes[0],
    },
    {
      key: "manager_changes",
      label: copy.tileLabels[1],
      value: data.counts.manager_changes,
      tone: "warn",
      note: copy.tileNotes[1],
    },
    {
      key: "new_schemes",
      label: copy.tileLabels[2],
      value: data.counts.new_schemes,
      tone: "neutral",
      note: copy.tileNotes[2],
    },
    {
      key: "unmatched",
      label: copy.tileLabels[3],
      value: data.counts.unmatched,
      tone: "pos",
      note: copy.tileNotes[3],
    },
  ];

  const tableRows = data.rows.map((row) => [
    row.scheme,
    row.before,
    row.after,
    changeCell(row.change),
  ]);

  return (
    <div className="ufa-card">
      <div className="ufa-pl-panel-head">
        <h3 className="ufa-pl-h3">{copy.previewTitle}</h3>
        <span className="ufa-pl-file-sub">
          <span>{copy.detected}</span>{" "}
          <b>{data.fund_house}</b>, <b>{data.period_label}</b> ·{" "}
          {canRun ? (
            <button
              type="button"
              className="ufa-pl-lnk-btn"
              data-clickable=""
              data-effect="open-choose-intake"
              onClick={onOpenChoose}
            >
              {copy.change}
            </button>
          ) : (
            <span>{copy.change}</span>
          )}
        </span>
      </div>

      <div className="ufa-pl-tiles-wrap">
        <KpiTiles columns={4} tiles={tiles} />
      </div>

      <DataTable heads={[...copy.previewHeaders]} rows={tableRows} />

      <div className="ufa-pl-ban-bottom">
        <Banner tone="info">
          <span>{copy.commitNote}</span> <b>{copy.undo}</b>{" "}
          <span>{copy.undoNote}</span>
        </Banner>
      </div>
    </div>
  );
}
