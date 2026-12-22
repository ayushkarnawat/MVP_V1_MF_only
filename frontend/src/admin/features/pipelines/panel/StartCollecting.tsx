import {
  checkWhatIHaveLabel,
  collectingTitleText,
  computeCollectNumbers,
  downloadsFolderLabel,
  hintBodyText,
  openHousePageLabel,
  pageOpenInNextTab,
  startCollectingLabel,
  stopLabel,
  whatToPickHeading,
} from "./copy/U2";
import { FileChecklist } from "./FileChecklist";
import { PanelButton } from "./PanelButton";
import type { DueItem, Intake, LocalNote, PanelUpload } from "./types";
import "./panel.css";
import "./collect.css";

export interface StartCollectingProps {
  item: DueItem;
  intake: Intake | null;
  uploads: PanelUpload[];
  notes: LocalNote[];
  closed: string[];
  onStart: () => void;
  onOpenPage: () => void;
  onCheck: () => void;
  onStop: () => void;
}

export function StartCollecting({
  item,
  intake,
  uploads,
  notes,
  closed,
  onStart,
  onOpenPage,
  onCheck,
  onStop,
}: StartCollectingProps) {
  const hintBox = (
    <div className="amc-hint amc-hint-flush">
      <b className="amc-hint-title">{whatToPickHeading}</b>
      <br />
      {hintBodyText(item.hint.pick, item.hint.avoid)}
    </div>
  );

  if (!intake) {
    return (
      <div className="amc-sec">
        {hintBox}
        <div className="amc-next-actions">
          <PanelButton
            primary
            onClick={onStart}
            effect="start-collect"
            testId="amc-collect-start"
          >
            {startCollectingLabel}
          </PanelButton>
        </div>
      </div>
    );
  }

  const { expected, got, hasList, pct } = computeCollectNumbers(
    intake,
    uploads,
    closed,
  );

  return (
    <>
      <div className="amc-sec">
        <div className="amc-collect-head">
          <b className="amc-collect-count" data-testid="amc-collect-count">
            {collectingTitleText(hasList, got, expected, intake.files.length)}
          </b>
          <span className="amc-mu2">{downloadsFolderLabel}</span>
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
        <div className="amc-mu2 amc-collect-tab-note">
          {pageOpenInNextTab(intake.short_name)}
        </div>
      </div>

      <FileChecklist
        intake={intake}
        uploads={uploads}
        notes={notes}
        closed={closed}
        rows={5}
      />

      <div className="amc-sec">
        {hintBox}
        <div className="amc-next-actions">
          <PanelButton primary onClick={onOpenPage} effect="open-house">
            {openHousePageLabel(intake.short_name)}
          </PanelButton>
          <PanelButton
            onClick={onCheck}
            disabled={intake.files.length === 0}
            effect="check-files"
            testId="amc-collect-check"
          >
            {checkWhatIHaveLabel}
          </PanelButton>
          <PanelButton
            onClick={onStop}
            effect="stop-collect"
            testId="amc-collect-stop"
          >
            {stopLabel}
          </PanelButton>
        </div>
      </div>
    </>
  );
}
