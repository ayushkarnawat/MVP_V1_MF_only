import { useState } from "react";
import { PanelButton } from "./PanelButton";
import {
  buildCheckLines,
  cancelLabel,
  checkHeadSubtitle,
  checkHeadTitle,
  checkSaveLabel,
  checkSummaryBox,
  replacesBox,
  seeSheetsLabel,
} from "./copy/U3";
import type { Intake } from "./types";
import "./panel.css";
import "./check.css";

export interface CheckResultViewProps {
  intake: Intake;
  autoSaveOn: boolean;
  /** The house's own sites: the "own site" line needs every file to come from one of them. */
  allowedHosts: string[];
  onSave: () => void;
  onCancel: () => void;
  onSeeSheets: () => void;
}

function CheckIcon({ tone }: { tone: "ok" | "warn" }) {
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
      <path d="m5 12 5 5 9-10" />
    </svg>
  );
}

export function CheckResultView({
  intake,
  autoSaveOn,
  allowedHosts,
  onSave,
  onCancel,
  onSeeSheets,
}: CheckResultViewProps) {
  const [submitted, setSubmitted] = useState<string | null>(null);
  const result = intake.result;

  if (!result) {
    return (
      <div data-testid="amc-check">
        <div className="amc-sec">
          <div className="amc-next-title">{checkHeadTitle(intake.short_name, intake.kind)}</div>
          <div className="amc-mu2">{checkHeadSubtitle(intake)}</div>
        </div>
      </div>
    );
  }

  const lines = buildCheckLines(intake, result, allowedHosts);
  const boxes = [replacesBox(result), checkSummaryBox(result, autoSaveOn)].filter((box) => box !== null);
  // One save per check: a new check of the same house may be saved again.
  const checkKey = `${intake.id}:${result.checked_at}`;
  const saveDisabled = intake.waiting || submitted === checkKey;

  const handleSave = () => {
    if (saveDisabled) return;
    setSubmitted(checkKey);
    onSave();
  };

  return (
    <div data-testid="amc-check">
      <div className="amc-sec">
        <div className="amc-next-title">{checkHeadTitle(intake.short_name, intake.kind)}</div>
        <div className="amc-mu2">{checkHeadSubtitle(intake)}</div>
      </div>

      <div className="amc-sec">
        {lines.map((line) => (
          <div className="amc-ck" data-testid="amc-check-line" key={line.key}>
            <span className={`amc-ck-ico amc-tone-${line.tone}`}>
              <CheckIcon tone={line.tone} />
            </span>
            <div className="amc-ck-body">
              <div className="amc-ck-title">{line.title}</div>
              {line.notes.map((note, index) => (
                <div className="amc-mu2" key={`${line.key}-${index}`}>
                  {note}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="amc-sec">
        {boxes.map((box) => (
          <div key={box.title} className={box.tone === "warn" ? "amc-hint amc-hint-flush amc-hint-warn" : "amc-hint amc-hint-flush"}>
            <b className="amc-hint-title">{box.title}</b>
            {box.body ? (
              <>
                <br />
                {box.body}
              </>
            ) : null}
          </div>
        ))}

        <div className={boxes.length ? "amc-next-actions" : "amc-next-actions amc-actions-solo"}>
          <PanelButton
            primary
            testId="amc-save"
            effect="save-intake"
            disabled={saveDisabled}
            onClick={handleSave}
          >
            {checkSaveLabel(intake.kind, result)}
          </PanelButton>
          <PanelButton effect="see-sheets" onClick={onSeeSheets}>
            {seeSheetsLabel}
          </PanelButton>
          <PanelButton effect="cancel-check" onClick={onCancel}>
            {cancelLabel}
          </PanelButton>
        </div>
      </div>
    </div>
  );
}
