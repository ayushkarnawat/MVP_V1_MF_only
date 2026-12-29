import { useState } from "react";
import { MIRA_COPY } from "./copy";
import { sendReaction } from "./miraApi";
import type { Do, Lang, Row, WideSheet } from "./types";
import { WideSheetView } from "./WideSheet";

export interface SecondYouSheetProps {
  sheet: WideSheet;
  allDecisions?: Row[];
  language?: Lang;
  onDo?: (d: Do) => void;
  onClose: () => void;
}

export function SecondYouSheet({
  sheet,
  allDecisions,
  language = "en",
  onDo,
  onClose,
}: SecondYouSheetProps) {
  const [showAll, setShowAll] = useState(false);

  const displaySheet: WideSheet =
    showAll && allDecisions
      ? {
          ...sheet,
          right: sheet.right.map(b =>
            b.type === "rows" && b.style === "checks" ? { ...b, rows: allDecisions } : b,
          ),
        }
      : sheet;

  const handleDo = (d: Do) => {
    if (d.kind === "ask" && d.text.toLowerCase().includes("show all") && allDecisions) {
      setShowAll(true);
      return;
    }
    onDo?.(d);
  };

  return <WideSheetView sheet={displaySheet} language={language} onDo={handleDo} onClose={onClose} />;
}

export interface OppositeDraftProps {
  text: string;
  language?: Lang;
  onClose?: () => void;
}

export function OppositeDraft({ text, language = "en", onClose }: OppositeDraftProps) {
  const copy = MIRA_COPY[language];
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    void navigator.clipboard?.writeText(text).catch(() => {});
    setCopied(true);
  };

  return (
    <div className="mira-sg">
      <b>{copy.draftTitle}</b>
      <p>{text}</p>
      <small className="mira-sm">{copy.draftNote}</small>
      <div className="mira-lgb">
        <button type="button" className="mira-pl mira-s" onClick={handleCopy}>
          {copied ? copy.copiedDraft : copy.copyDraft}
        </button>
        {onClose && (
          <button type="button" className="mira-pl" onClick={onClose}>
            {copy.receiptClose}
          </button>
        )}
      </div>
    </div>
  );
}

export interface OppositeTurnProps {
  turnId: string;
  language?: Lang;
  draftText: string;
  children: (actions: {
    folded: boolean;
    showDraft: boolean;
    onBothRight: () => void;
    onWriteDraft: () => void;
    onCloseDraft: () => void;
  }) => React.ReactNode;
}

export function OppositeTurn({
  turnId,
  language = "en",
  draftText,
  children,
}: OppositeTurnProps) {
  const copy = MIRA_COPY[language];
  const [folded, setFolded] = useState(false);
  const [showDraft, setShowDraft] = useState(false);

  const onBothRight = () => {
    setFolded(true);
    void sendReaction({ target: "turn", id: turnId, value: "both_right" }).catch(() => {});
  };

  if (folded) {
    return <p className="mira-sm">{copy.bothRightNoted}</p>;
  }

  return (
    <>
      {children({
        folded,
        showDraft,
        onBothRight,
        onWriteDraft: () => setShowDraft(true),
        onCloseDraft: () => setShowDraft(false),
      })}
      {showDraft && (
        <OppositeDraft text={draftText} language={language} onClose={() => setShowDraft(false)} />
      )}
    </>
  );
}
