import { useState } from "react";
import { MIRA_COPY } from "./copy";
import type { Lang } from "./types";

/** A text to copy. Mira sends nothing. */
export function DraftCard({ title, text, language = "en", onClose }: { title: string; text: string; language?: Lang; onClose: () => void }) {
  const copy = MIRA_COPY[language];
  const [state, setState] = useState<"" | "copied" | "failed">("");
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setState("copied");
    } catch {
      setState("failed");
    }
  };
  return (
    <div className="mira-sg" role="group" aria-label={title}>
      <b>{title}</b>
      <p style={{ whiteSpace: "pre-wrap", userSelect: "text" }}>{text}</p>
      <small className="mira-sm" role="status">{state === "failed" ? copy.copyFailed : copy.draftNote}</small>
      <div className="mira-lgb">
        <button type="button" className="mira-pl mira-s" onClick={() => void handleCopy()}>
          {state === "copied" ? copy.copiedDraft : copy.copyDraft}
        </button>
        <button type="button" className="mira-pl" onClick={onClose}>{copy.receiptClose}</button>
      </div>
    </div>
  );
}
