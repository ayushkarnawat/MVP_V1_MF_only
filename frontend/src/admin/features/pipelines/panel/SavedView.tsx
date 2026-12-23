import { useState } from "react";
import { PanelButton } from "./PanelButton";
import {
  cancelLabel,
  clearFolderLabel,
  clearFolderPrompt,
  deleteLabel,
  nextHouseLabel,
  openHistoryLabel,
  savedFooterNote,
  savedRowStatus,
  savedRowSubtitle,
  savedSubtitle,
  savedTitle,
} from "./copy/U3";
import type { DueItem, Intake } from "./types";
import "./panel.css";
import "./check.css";

export interface SavedViewProps {
  saved: Intake[];
  next: DueItem | null;
  folderFiles: number;
  onNext: (item: DueItem) => void;
  onHistory: () => void;
  onClearFolder: () => void;
}

export function SavedView({
  saved,
  next,
  folderFiles,
  onNext,
  onHistory,
  onClearFolder,
}: SavedViewProps) {
  const [confirmingClear, setConfirmingClear] = useState(false);
  const [cleared, setCleared] = useState(false);

  const handleConfirmDelete = () => {
    if (cleared) return;
    setCleared(true);
    setConfirmingClear(false);
    onClearFolder();
  };

  return (
    <div>
      <div className="amc-sec">
        <div className="amc-next-title">{savedTitle}</div>
        <div className="amc-mu2">{savedSubtitle}</div>
      </div>

      <div className="amc-sec amc-sec-list">
        {saved.map((intake) => {
          const status = savedRowStatus(intake);
          return (
            <div className="amc-er amc-er-static" data-testid="amc-saved-row" key={intake.id}>
              <div className="amc-er-main">
                <div className="amc-er-name">
                  {intake.short_name} · {intake.kind}
                </div>
                <div className="amc-mu2">{savedRowSubtitle(intake)}</div>
              </div>
              <span className={`amc-er-status amc-tone-${status.tone}`}>{status.label}</span>
            </div>
          );
        })}
      </div>

      <div className="amc-sec">
        <div className="amc-mu2">{savedFooterNote}</div>

        {confirmingClear ? (
          <>
            <div className="amc-clear-prompt">{clearFolderPrompt(folderFiles)}</div>
            <div className="amc-next-actions">
              <PanelButton
                primary
                effect="confirm-clear-folder"
                disabled={cleared}
                onClick={handleConfirmDelete}
              >
                {deleteLabel}
              </PanelButton>
              <PanelButton effect="cancel-clear-folder" onClick={() => setConfirmingClear(false)}>
                {cancelLabel}
              </PanelButton>
            </div>
          </>
        ) : (
          <div className="amc-next-actions">
            {next ? (
              <PanelButton
                primary
                testId="amc-next-house"
                effect="next-house"
                onClick={() => onNext(next)}
              >
                {nextHouseLabel(next.short_name)}
              </PanelButton>
            ) : null}
            <PanelButton effect="open-history" onClick={onHistory}>
              {openHistoryLabel}
            </PanelButton>
            {folderFiles > 0 ? (
              <PanelButton
                testId="amc-clear-folder"
                effect="ask-clear-folder"
                onClick={() => setConfirmingClear(true)}
              >
                {clearFolderLabel}
              </PanelButton>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}
