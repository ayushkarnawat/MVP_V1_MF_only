import { MIRA_COPY } from "../copy";
import type { Lang } from "../types";
import type { LivesOwnDraft } from "../uiTypes";

export interface OwnGoalProps {
  active: boolean;
  draft?: LivesOwnDraft | null;
  hidden?: boolean;
  language?: Lang;
  onExample?: (text: string) => void;
  onConfirm?: () => void;
  onRedo?: () => void;
}

export function OwnGoal({
  active,
  draft = null,
  hidden = false,
  language = "en",
  onExample,
  onConfirm,
  onRedo,
}: OwnGoalProps) {
  const copy = MIRA_COPY[language];

  return (
    <div id="mira-lvn" className={active ? "" : "mira-off"}>
      <div id="mira-lnb">
        {!active ? null : draft ? (
          <>
            <div className="mira-sg">
              <div className="mira-lgr">
                <span>{copy.livesCostToday}</span>
                <b>{hidden ? "••••" : draft.costToday}</b>
              </div>
              <div className="mira-lgr">
                <span>{copy.livesWhen}</span>
                <b>{draft.when}</b>
              </div>
              <div className="mira-lgr">
                <span>{copy.livesCostByThen}</span>
                <b>{hidden ? "••••" : draft.costByThen}</b>
              </div>
            </div>
            <div className="mira-bt">
              <button type="button" className="mira-go" data-yes="" onClick={onConfirm}>
                {copy.livesYesShowMe}
              </button>
              <button type="button" data-redo="" onClick={onRedo}>
                {copy.livesStartAgain}
              </button>
            </div>
          </>
        ) : (
          <div className="mira-bt">
            {copy.livesOwnExamples.map(eg => (
              <button key={eg} type="button" data-eg={eg} onClick={() => onExample?.(eg)}>
                {eg}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
