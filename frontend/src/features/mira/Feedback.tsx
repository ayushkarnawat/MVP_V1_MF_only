import { useState } from "react";
import { MIRA_COPY } from "./copy";
import { sendTurnFeedback } from "./miraApi";
import type { Lang } from "./types";

export function Feedback({
  turnId,
  language = "en",
}: {
  turnId: string;
  language?: Lang;
}) {
  const copy = MIRA_COPY[language];
  const [choice, setChoice] = useState<boolean | null>(null);
  const [reason, setReason] = useState<string | null>(null);

  const submit = (helpful: boolean, selectedReason?: string) => {
    setChoice(helpful);
    if (selectedReason) setReason(selectedReason);
    void sendTurnFeedback(turnId, { helpful, reason: selectedReason }).catch(() => {});
  };

  if (choice === true || (choice === false && reason !== null)) {
    return <p className="mira-sm">{copy.feedbackThanks}</p>;
  }

  if (choice === false) {
    return (
      <div className="mira-lgb" role="group" aria-label={copy.feedbackPrompt}>
        {copy.feedbackReasons.slice(0, 4).map(r => (
          <button
            key={r}
            type="button"
            className="mira-pl"
            onClick={() => submit(false, r)}
          >
            {r}
          </button>
        ))}
      </div>
    );
  }

  return (
    <div className="mira-lgb" role="group" aria-label={copy.feedbackPrompt}>
      <span className="mira-d">{copy.feedbackPrompt}</span>
      <button type="button" className="mira-pl" onClick={() => submit(true)}>
        {copy.feedbackYes}
      </button>
      <button type="button" className="mira-pl" onClick={() => setChoice(false)}>
        {copy.feedbackNo}
      </button>
    </div>
  );
}
