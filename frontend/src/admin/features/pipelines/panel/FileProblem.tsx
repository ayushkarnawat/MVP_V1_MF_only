import { PanelButton } from "./PanelButton";
import { fileProblemCopy, noteProblemCopy, tryAgainLabel, type ProblemTone } from "./copy/U4";
import type { IntakeFile, LocalNote } from "./types";
import "./panel.css";
import "./problems.css";

export interface FileProblemProps {
  file?: IntakeFile;
  note?: LocalNote;
  house: string;
  period: string;
  onRetry: (name: string) => void;
}

function ProblemIcon({ tone }: { tone: ProblemTone }) {
  if (tone === "bad") {
    return (
      <svg
        viewBox="0 0 24 24"
        width="16"
        height="16"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M6 6l12 12M18 6 6 18" />
      </svg>
    );
  }
  if (tone === "warn") {
    return (
      <svg
        viewBox="0 0 24 24"
        width="16"
        height="16"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M12 3 2 20h20z" />
        <path d="M12 10v4M12 17h.01" />
      </svg>
    );
  }
  return (
    <svg
      viewBox="0 0 24 24"
      width="16"
      height="16"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </svg>
  );
}

export function FileProblem({ file, note, house, period, onRetry }: FileProblemProps) {
  const copy = file
    ? fileProblemCopy(file.result, file.name, file.date_found, file.other_house, house, period)
    : note
      ? noteProblemCopy(note, house)
      : null;

  if (!copy) {
    return null;
  }

  return (
    <div className="amc-ck" data-testid="amc-problem">
      <span className={`amc-ck-icon amc-tone-${copy.tone}`}>
        <ProblemIcon tone={copy.tone} />
      </span>
      <div className="amc-ck-body">
        <div className="amc-ck-title">{copy.title}</div>
        {copy.note ? <div className="amc-mu2 amc-ck-note">{copy.note}</div> : null}
        {copy.canRetry && note ? (
          <div className="amc-ck-retry">
            <PanelButton effect="retry-file" onClick={() => onRetry(note.name)}>
              {tryAgainLabel}
            </PanelButton>
          </div>
        ) : null}
      </div>
    </div>
  );
}
