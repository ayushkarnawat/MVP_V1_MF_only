import { useState } from "react";
import {
  checkWhatIHaveLabel,
  collectCountText,
  collectHeading,
  computeCollectNumbers,
  doneLabel,
  fundWasClosedLabel,
  keepDownloadingNote,
  listFromLastMonth,
  oneFilePerScheme,
} from "./copy/U2";
import { FileChecklist } from "./FileChecklist";
import { PanelButton } from "./PanelButton";
import type { Intake, LocalNote, PanelUpload } from "./types";
import "./panel.css";
import "./collect.css";

export interface CollectViewProps {
  intake: Intake;
  uploads: PanelUpload[];
  notes: LocalNote[];
  closed: string[];
  onCheck: () => void;
  onClosed: (labels: string[]) => void;
}

export function CollectView({
  intake,
  uploads,
  notes,
  closed,
  onCheck,
  onClosed,
}: CollectViewProps) {
  const [choosing, setChoosing] = useState(false);
  const [ticked, setTicked] = useState<string[]>([]);

  const { missing, expected, got, hasList, pct } = computeCollectNumbers(
    intake,
    uploads,
    closed,
  );

  const toggleTicked = (label: string) => {
    setTicked((prev) =>
      prev.includes(label) ? prev.filter((item) => item !== label) : [...prev, label],
    );
  };

  const handleDone = () => {
    const tickedSet = new Set(ticked);
    const ordered = missing.filter((label) => tickedSet.has(label));
    if (ordered.length > 0) {
      onClosed(ordered);
    }
    setTicked([]);
    setChoosing(false);
  };

  return (
    <>
      <div className="amc-sec">
        <div className="amc-next-title">{collectHeading(intake.short_name, intake.kind)}</div>
        {expected > 1 ? (
          <div className="amc-mu2 amc-next-sub">{oneFilePerScheme}</div>
        ) : null}
      </div>

      <div className="amc-sec">
        <div className="amc-collect-head">
          <b className="amc-collect-count" data-testid="amc-collect-count">
            {collectCountText(hasList, got, expected, intake.files.length)}
          </b>
          {hasList ? <span className="amc-mu2">{listFromLastMonth}</span> : null}
        </div>
        {hasList ? (
          <div
            className="amc-prog"
            role="progressbar"
            aria-valuenow={pct}
            aria-valuemin={0}
            aria-valuemax={100}
            data-testid="amc-collect-progress"
          >
            <i className="amc-prog-fill" style={{ width: `${pct}%` }} />
          </div>
        ) : null}
      </div>

      <FileChecklist
        intake={intake}
        uploads={uploads}
        notes={notes}
        closed={closed}
        rows={6}
        choosing={choosing}
        selected={ticked}
        onToggle={toggleTicked}
      />

      <div className="amc-sec">
        {hasList ? (
          <div className="amc-hint amc-hint-flush">{keepDownloadingNote}</div>
        ) : null}
        <div
          className={
            hasList ? "amc-next-actions" : "amc-next-actions amc-next-actions-flush"
          }
        >
          {choosing ? (
            <PanelButton
              onClick={handleDone}
              effect="done-closed"
              testId="amc-collect-done"
            >
              {doneLabel}
            </PanelButton>
          ) : (
            <>
              <PanelButton
                onClick={onCheck}
                disabled={intake.files.length === 0}
                effect="check-files"
                testId="amc-collect-check"
              >
                {checkWhatIHaveLabel}
              </PanelButton>
              {missing.length > 0 ? (
                <PanelButton
                  onClick={() => setChoosing(true)}
                  effect="mark-closed"
                  testId="amc-collect-closed"
                >
                  {fundWasClosedLabel}
                </PanelButton>
              ) : null}
            </>
          )}
        </div>
      </div>
    </>
  );
}
