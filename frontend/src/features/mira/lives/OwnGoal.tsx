import { MIRA_COPY } from "../copy";
import type { Lang, Row } from "../types";
import { maskMoney } from "./mask";

export interface OwnGoalProps {
  active: boolean;
  /** True: what Mira understood, to confirm. False: examples or choices to tap. */
  card?: boolean;
  rows?: Row[];
  examples?: string[];
  busy?: boolean;
  hidden?: boolean;
  language?: Lang;
  onExample?: (text: string) => void;
  onConfirm?: () => void;
  onRedo?: () => void;
}

export function OwnGoal({ active, card = false, rows = [], examples = [], busy = false, hidden = false, language = "en", onExample, onConfirm, onRedo }: OwnGoalProps) {
  const copy = MIRA_COPY[language];
  return (
    <div id="mira-lvn" className={active ? "" : "mira-off"}>
      <div id="mira-lnb">
        {!active ? null : card ? (
          <>
            <div className="mira-sg">
              {rows.map(row => (
                <div key={row.label} className="mira-lgr">
                  <span>{row.label}</span>
                  <b>{maskMoney(row.value ?? "", hidden)}</b>
                </div>
              ))}
            </div>
            <div className="mira-bt">
              <button type="button" className="mira-go" data-yes="" disabled={busy} onClick={onConfirm}>{copy.livesYesShowMe}</button>
              <button type="button" data-redo="" disabled={busy} onClick={onRedo}>{copy.livesStartAgain}</button>
            </div>
          </>
        ) : (
          <div className="mira-bt">
            {examples.map(eg => (
              <button key={eg} type="button" data-eg={eg} disabled={busy} onClick={() => onExample?.(eg)}>{eg}</button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
