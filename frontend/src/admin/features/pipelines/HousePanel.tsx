import { useEffect, useRef, useState } from "react";
import { DropZone } from "./DropZone";
import { CheckResultView } from "./panel/CheckResultView";
import { FileChecklist } from "./panel/FileChecklist";
import { PanelButton } from "./panel/PanelButton";
import { PanelNotice } from "./panel/PanelNotice";
import { PanelShell } from "./panel/PanelShell";
import { ProblemsView } from "./panel/ProblemsView";
import { SavedView } from "./panel/SavedView";
import { SheetsTable } from "./panel/SheetsTable";
import { StartCollecting } from "./panel/StartCollecting";
import { formatMonthYear } from "./panel/copy/U1";
import { checkWhatIHaveLabel, collectHeading, openHousePageLabel } from "./panel/copy/U2";
import { noteProblemCopy, tryAgainLabel } from "./panel/copy/U4";
import { u5bCopy } from "./panel/copy/U5b";
import type { DueItem } from "./panel/types";
import type { PanelActions, PanelState } from "./panel/usePanelState";
import "./panel/panel.css";
import "./pipelinesView.css";

export interface HousePanelProps {
  item: DueItem;
  period: string;
  state: PanelState;
  actions: PanelActions;
  way: "collect" | "drop";
  onWay: (way: "collect" | "drop") => void;
  canCollect: boolean;
  next: DueItem | null;
  onNext: (item: DueItem) => void;
  onOpenPage: () => void;
  onHistory: () => void;
  onClose: () => void;
}

const noop = () => undefined;
const DROP_NOTE_KINDS = new Set(["too_large", "wrong_type", "send_failed"]);

export function HousePanel({
  item,
  period,
  state,
  actions,
  way,
  onWay,
  canCollect,
  next,
  onNext,
  onOpenPage,
  onHistory,
  onClose,
}: HousePanelProps) {
  const asideRef = useRef<HTMLElement>(null);
  const [showSheets, setShowSheets] = useState(false);

  useEffect(() => {
    asideRef.current?.focus();
  }, []);

  useEffect(() => {
    setShowSheets(false);
  }, [state.screen, state.intake?.id]);

  const handleKeyDown = (event: React.KeyboardEvent<HTMLElement>) => {
    if (event.key !== "Escape") return;
    if (document.querySelector("dialog[open], [role='dialog']")) return;
    onClose();
  };

  const intake = state.intake;
  const showFolderNotice = way === "collect" && state.screen === "collect" && canCollect;
  const activeCollectIntake = state.collecting && intake ? intake : null;
  const dropNotes = state.notes.filter((note) => DROP_NOTE_KINDS.has(note.kind));
  const hasFilesOrUploads = (intake !== null && intake.files.length > 0) || state.uploads.length > 0;
  const dropCheckDisabled =
    state.uploads.length > 0 ||
    !intake ||
    intake.files.length === 0 ||
    intake.status === "checking";

  return (
    <aside
      ref={asideRef}
      tabIndex={-1}
      aria-label={u5bCopy.panelTitle}
      className="amc-house-panel"
      data-testid="amc-house-panel"
      onKeyDown={handleKeyDown}
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => event.preventDefault()}
    >
      <PanelShell title={u5bCopy.panelTitle} badge={formatMonthYear(period)}>
        {state.offline ? (
          <PanelNotice kind="offline" onAction={() => void actions.sendWaiting()} />
        ) : null}
        {showFolderNotice && state.folderState === "none" ? (
          <PanelNotice kind="folder" onAction={() => void actions.chooseFolder()} />
        ) : null}
        {showFolderNotice && state.folderState === "ask" ? (
          <PanelNotice kind="folder_again" onAction={() => void actions.chooseFolder()} />
        ) : null}
        {state.busyElsewhere ? (
          <div className="amc-sec" role="status">
            {u5bCopy.busyElsewhereText}
          </div>
        ) : null}
        {intake?.error === "check_stopped" ? (
          <PanelNotice kind="stopped" onAction={() => void actions.checkNow()} />
        ) : null}
        {intake?.waiting ? <PanelNotice kind="waiting" onAction={noop} /> : null}
        {intake?.status === "checking" && !intake.waiting ? (
          <PanelNotice kind="checking" fileCount={intake.files.length} onAction={noop} />
        ) : null}

        {state.screen === "check" && intake ? (
          showSheets ? (
            <SheetsTable
              sheets={intake.result?.sheets ?? []}
              onBack={() => setShowSheets(false)}
            />
          ) : (
            <CheckResultView
              intake={intake}
              autoSaveOn={state.due?.auto_save ?? false}
              onSave={() => void actions.saveNow()}
              onCancel={() => void actions.cancel()}
              onSeeSheets={() => setShowSheets(true)}
            />
          )
        ) : null}

        {state.screen === "problems" && intake ? (
          <ProblemsView
            intake={intake}
            notes={state.notes}
            onOpenPage={onOpenPage}
            onSaveGood={() => void actions.saveNow()}
            onRetry={(name) => void actions.retry(name)}
          />
        ) : null}

        {state.screen === "saved" ? (
          <SavedView
            saved={state.savedThisSession}
            next={next}
            folderFiles={state.folderFiles}
            onNext={onNext}
            onHistory={onHistory}
            onClearFolder={() => void actions.clearFolder()}
          />
        ) : null}

        {state.screen === "collect" || state.screen === "list" ? (
          <>
            <div className="amc-sec">
              <div className="amc-next-title">{collectHeading(item.short_name, item.kind)}</div>
              <div className="amc-mu2">
                {u5bCopy.houseSubtitle(period, item.last_month_files.length)}
              </div>
            </div>

            <div className="amc-sec">
              <div className="amc-way-group" role="group" aria-label={u5bCopy.howToLoadLabel}>
                <PanelButton
                  primary={way === "collect"}
                  disabled={!canCollect}
                  effect="choose-collect"
                  testId="amc-way-collect"
                  onClick={() => onWay("collect")}
                >
                  {u5bCopy.collectWayLabel}
                  {way === "collect" ? (
                    <span className="amc-sr-only"> {u5bCopy.chosenLabel}</span>
                  ) : null}
                </PanelButton>
                <PanelButton
                  primary={way === "drop"}
                  effect="choose-drop"
                  testId="amc-way-drop"
                  onClick={() => onWay("drop")}
                >
                  {u5bCopy.dropWayLabel}
                  {way === "drop" ? (
                    <span className="amc-sr-only"> {u5bCopy.chosenLabel}</span>
                  ) : null}
                </PanelButton>
              </div>
            </div>

            {way === "collect" ? (
              <>
                <StartCollecting
                  item={item}
                  intake={activeCollectIntake}
                  uploads={state.uploads}
                  notes={state.notes}
                  closed={state.closed}
                  onStart={() => void actions.start(item)}
                  onOpenPage={onOpenPage}
                  onCheck={() => void actions.checkNow()}
                  onStop={actions.stop}
                />
                {!activeCollectIntake && intake && intake.files.length > 0 ? (
                  <>
                    <FileChecklist
                      intake={intake}
                      uploads={state.uploads}
                      notes={state.notes}
                      closed={state.closed}
                      rows={5}
                    />
                    <div className="amc-sec">
                      <PanelButton
                        effect="check-files"
                        onClick={() => void actions.checkNow()}
                      >
                        {checkWhatIHaveLabel}
                      </PanelButton>
                    </div>
                  </>
                ) : null}
              </>
            ) : (
              <>
                <div className="amc-sec">
                  <div className="amc-mu2 amc-step-heading">{u5bCopy.dropStep1Title}</div>
                  <div className="amc-step-body">
                    {u5bCopy.choosePickText(item.hint.pick, item.hint.avoid)}
                  </div>
                  <div className="amc-next-actions">
                    <PanelButton
                      primary
                      effect="open-page"
                      testId="amc-open-page"
                      onClick={onOpenPage}
                    >
                      {openHousePageLabel(item.short_name)}
                    </PanelButton>
                  </div>
                </div>

                <div className="amc-sec">
                  <div className="amc-mu2 amc-step-heading">{u5bCopy.dropStep2Title}</div>
                  <DropZone onFiles={(files) => void actions.dropFiles(files)} />
                  {dropNotes.length > 0 ? (
                    <div className="amc-drop-notes">
                      {dropNotes.map((note, index) => {
                        const copy = noteProblemCopy(note, item.short_name);
                        const toneClass =
                          copy.tone === "bad" ? "amc-tone-bad" : "amc-tone-warn";
                        return (
                          <div
                            key={`${note.kind}-${note.name}-${index}`}
                            className="amc-drop-note"
                          >
                            <div className={toneClass}>{copy.title}</div>
                            {copy.note ? <div className="amc-mu2">{copy.note}</div> : null}
                            {copy.canRetry ? (
                              <PanelButton
                                effect="retry-file"
                                onClick={() => void actions.retry(note.name)}
                              >
                                {tryAgainLabel}
                              </PanelButton>
                            ) : null}
                          </div>
                        );
                      })}
                    </div>
                  ) : null}
                </div>

                <div className="amc-sec">
                  <div className="amc-mu2 amc-step-heading">{u5bCopy.dropStep3Title}</div>
                  {!hasFilesOrUploads ? (
                    <div className="amc-mu2 amc-step-body">{u5bCopy.dropStep3Empty}</div>
                  ) : (
                    <>
                      {intake ? (
                        <div className="amc-drop-list">
                          <FileChecklist
                            intake={intake}
                            uploads={state.uploads}
                            notes={state.notes}
                            closed={state.closed}
                            rows={5}
                          />
                        </div>
                      ) : null}
                      <div className="amc-next-actions">
                        <PanelButton
                          primary
                          effect="check-files"
                          testId="amc-drop-check"
                          disabled={dropCheckDisabled}
                          onClick={() => void actions.checkNow()}
                        >
                          {checkWhatIHaveLabel}
                        </PanelButton>
                      </div>
                    </>
                  )}
                </div>
              </>
            )}
          </>
        ) : null}
      </PanelShell>
    </aside>
  );
}
