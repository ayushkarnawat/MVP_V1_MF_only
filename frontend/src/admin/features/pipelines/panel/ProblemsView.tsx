import { useRef, useState } from "react";
import { FileProblem } from "./FileProblem";
import { PanelButton } from "./PanelButton";
import {
  openPageAgainLabel,
  problemsHeaderSubtitle,
  problemsHeaderTitle,
  saveGoodFilesLabel,
  whatToDoBody,
  whatToDoHeading,
} from "./copy/U4";
import type { Intake, LocalNote } from "./types";
import "./panel.css";
import "./problems.css";

export interface ProblemsViewProps {
  intake: Intake;
  notes: LocalNote[];
  onOpenPage: () => void;
  onSaveGood: () => void;
  onRetry: (name: string) => void;
}

export function ProblemsView({ intake, notes, onOpenPage, onSaveGood, onRetry }: ProblemsViewProps) {
  const [savePressed, setSavePressed] = useState(false);
  const saveLockRef = useRef(false);

  const wrongMonthOrHouse = intake.files.filter(
    (file) => file.result === "wrong_month" || file.result === "wrong_house",
  );
  const noTableFiles = intake.files.filter((file) => file.result === "no_table");
  const unreadableFiles = intake.files.filter((file) => file.result === "unreadable");
  const goodCount = intake.files.filter((file) => file.result === "ok").length;
  const hasWrongMonth = intake.files.some((file) => file.result === "wrong_month");

  const handleSaveGood = () => {
    if (saveLockRef.current) {
      return;
    }
    saveLockRef.current = true;
    setSavePressed(true);
    onSaveGood();
  };

  return (
    <>
      <div className="amc-sec">
        <div className="amc-next-title">{problemsHeaderTitle(intake.short_name, intake.kind)}</div>
        <div className="amc-mu2">{problemsHeaderSubtitle}</div>
      </div>

      <div className="amc-sec">
        {wrongMonthOrHouse.map((file) => (
          <FileProblem
            key={`file-${file.name}-${file.received_at}`}
            file={file}
            house={intake.short_name}
            period={intake.period}
            onRetry={onRetry}
          />
        ))}
        {notes.map((note, index) => (
          <FileProblem
            key={`note-${note.kind}-${note.name}-${index}`}
            note={note}
            house={intake.short_name}
            period={intake.period}
            onRetry={onRetry}
          />
        ))}
        {noTableFiles.map((file) => (
          <FileProblem
            key={`file-${file.name}-${file.received_at}`}
            file={file}
            house={intake.short_name}
            period={intake.period}
            onRetry={onRetry}
          />
        ))}
        {unreadableFiles.map((file) => (
          <FileProblem
            key={`file-${file.name}-${file.received_at}`}
            file={file}
            house={intake.short_name}
            period={intake.period}
            onRetry={onRetry}
          />
        ))}
      </div>

      <div className="amc-sec">
        {hasWrongMonth ? (
          <div className="amc-hint amc-hint-flush" data-testid="amc-problem-todo">
            <div className="amc-hint-title">{whatToDoHeading}</div>
            <div>{whatToDoBody(intake.period)}</div>
          </div>
        ) : null}
        <div className="amc-next-actions">
          <PanelButton primary effect="open-page" onClick={onOpenPage}>
            {openPageAgainLabel}
          </PanelButton>
          {goodCount > 0 ? (
            <PanelButton
              effect="save-good"
              testId="amc-save-good"
              disabled={savePressed}
              onClick={handleSaveGood}
            >
              {saveGoodFilesLabel(goodCount)}
            </PanelButton>
          ) : null}
        </div>
      </div>
    </>
  );
}
