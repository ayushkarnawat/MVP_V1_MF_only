import { useState } from "react";
import { MIRA_COPY } from "./copy";
import type { Lang } from "./types";

/** A delete asks once before it happens. The second button is the one that deletes. */
export function SureButton({ label, question, language = "en", disabled, plain, onSure }: {
  label: string;
  question: string;
  language?: Lang;
  disabled?: boolean;
  plain?: boolean;
  onSure: () => void;
}) {
  const copy = MIRA_COPY[language];
  const [asking, setAsking] = useState(false);
  if (!asking) {
    return (
      <button type="button" className="mira-pl" style={plain ? { border: 0, padding: 0 } : undefined} disabled={disabled} onClick={() => setAsking(true)}>
        {label}
      </button>
    );
  }
  return (
    <span className="mira-sure" role="group" aria-label={question}>
      <span className="mira-sm">{question}</span>
      <button type="button" className="mira-pl mira-s" disabled={disabled} onClick={() => { setAsking(false); onSure(); }}>{copy.yesDelete}</button>
      <button type="button" className="mira-pl" autoFocus onClick={() => setAsking(false)}>{copy.cancel}</button>
    </span>
  );
}
