import { adminErrorCopy } from "../../../shell/adminErrorCopy";
import { PanelButton } from "./PanelButton";
import { noteProblemCopy, tryAgainLabel } from "./copy/U4";
import type { LocalNote } from "./types";
import "../pipelinesView.css";

const KINDS = new Set(["too_large", "wrong_type", "send_failed"]);

/** Files that did not reach the server, while collecting or dropping. `section` adds the panel's own padding. */
export function FileNotes({ notes, house, onRetry, section = false }: {
  notes: LocalNote[]; house: string; onRetry: (name: string) => void; section?: boolean;
}) {
  const shown = notes.filter((note) => KINDS.has(note.kind));
  if (shown.length === 0) return null;
  const list = (
    <div className="amc-drop-notes" role="status">
      {shown.map((note) => {
        const copy = noteProblemCopy(note, house);
        return (
          <div key={`${note.kind}-${note.name}`} className="amc-drop-note">
            <div className={copy.tone === "bad" ? "amc-tone-bad" : "amc-tone-warn"}>{copy.title}</div>
            {copy.note ? <div className="amc-mu2">{copy.note}</div> : null}
            {copy.canRetry ? (
              <PanelButton effect="retry-file" onClick={() => onRetry(note.name)}>
                {tryAgainLabel}
              </PanelButton>
            ) : null}
          </div>
        );
      })}
    </div>
  );
  return section ? <div className="amc-sec">{list}</div> : list;
}

export function PanelError() {
  return <div className="amc-sec amc-tone-bad" role="alert">{adminErrorCopy.message}</div>;
}
