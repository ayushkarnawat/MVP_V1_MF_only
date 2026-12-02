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
    return <span className="ad-chip ad-chip-warn">{change}</span>;
  }
  if (change === "New scheme") {
    return <span className="ad-chip ad-chip-info">{change}</span>;
  }
  return <span className="ad-pl-same">{change}</span>;
}

function renderAfterManagers(before: string, after: string, change: string) {
  if (change !== "Manager changed") return after;
  const beforeSet = new Set(before.split(",").map((s) => s.trim()).filter(Boolean));
  const parts = after.split(",").map((s) => s.trim()).filter(Boolean);
  if (parts.length === 0) return after;
  return (
    <>
      {parts.map((name, idx) => {
        const isNew = !beforeSet.has(name);
        return (
          <span key={`${name}-${idx}`}>
            {idx > 0 ? ", " : null}
            {isNew ? <b>{name}</b> : name}
          </span>
        );
      })}
    </>
  );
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
    renderAfterManagers(row.before, row.after, row.change),
    changeCell(row.change),
  ]);

  return (
    <div className="ad-card">
      <div className="ad-pl-panel-head">
        <h3 className="ad-pl-h3">{copy.previewTitle}</h3>
        <span className="ad-pl-file-sub">
          <span>{copy.detected}</span>{" "}
          <b>{data.fund_house}</b>, <b>{data.period_label}</b> ·{" "}
          {canRun ? (
            <button
              type="button"
              className="ad-pl-lnk-btn"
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

      <div className="ad-pl-tiles-wrap">
        <KpiTiles columns={4} tiles={tiles} />
      </div>

      <DataTable heads={[...copy.previewHeaders]} rows={tableRows} />

      <div className="ad-pl-ban-bottom">
        <Banner tone="info">
          <span>{copy.commitNote}</span> <b>{copy.undo}</b>{" "}
          <span>{copy.undoNote}</span>
        </Banner>
      </div>
    </div>
  );
}
