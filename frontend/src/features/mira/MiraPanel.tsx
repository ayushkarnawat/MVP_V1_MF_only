import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { AnswerBlocks } from "./AnswerBlocks";
import type { Again } from "./blocks/Chart";
import { Composer } from "./Composer";
import { ContextChips } from "./ContextChips";
import { MIRA_COPY } from "./copy";
import { Feedback } from "./Feedback";
import { Highlight } from "./Highlight";
import { getReceipt, saveReceiptPdf } from "./miraApi";
import { PanelHeader } from "./PanelHeader";
import { ReceiptSheet } from "./ReceiptSheet";
import { StartView } from "./StartView";
import { StepsLine } from "./StepsLine";
import { Talk } from "./Talk";
import type { Briefing, Chip, Do, Lang, MiraStatus, Receipt, Turn } from "./types";

/** The same question once more, for another person or another slider value. The new answer takes the old one's place. */
export interface AskAgain extends Again { replace: string }

export interface MiraPanelProps {
  status: MiraStatus | null;
  language?: Lang;
  chips: Chip[];
  briefing: Briefing | null;
  turns: Turn[];
  streaming: boolean;
  steps: string[];
  pendingQuestion: string | null;
  streamError: { text: string; retry: boolean } | null;
  suggestions?: readonly string[];
  scopeNotice: string | null;
  consentNeeded: boolean;
  highlight: string | null;
  onClose: () => void;
  onNewChat: () => void;
  onAsk: (text: string, again?: AskAgain) => void;
  onStop: () => void;
  onRetry: () => void;
  onReact?: (d: Extract<Do, { kind: "react" }>) => void;
  onNavigate?: (href: string, card?: string) => void;
  onOpenSheet?: (sheet: import("./types").Sheet) => void;
  onOpenPrivacy?: () => void;
}

function download(file: Blob, name: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export function MiraPanel({
  status,
  language = "en",
  chips,
  briefing,
  turns,
  streaming,
  steps,
  pendingQuestion,
  streamError,
  suggestions,
  scopeNotice,
  consentNeeded,
  highlight,
  onClose,
  onNewChat,
  onAsk,
  onStop,
  onRetry,
  onReact,
  onNavigate,
  onOpenSheet,
  onOpenPrivacy,
}: MiraPanelProps) {
  const copy = MIRA_COPY[language];
  const [draft, setDraft] = useState("");
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [receiptState, setReceiptState] = useState<{
    id: string;
    data: Receipt | null;
    loading: boolean;
    error: string | null;
    savingPdf: boolean;
  } | null>(null);

  // Before the panel is painted, so that an Escape right after opening is not missed.
  useLayoutEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      // A dialog or menu of the page beside Mira closes first.
      const elsewhere = document.activeElement?.closest('[role="dialog"], [role="menu"], [role="listbox"]');
      if (e.key === "Escape" && !receiptState && !e.defaultPrevented && !elsewhere) {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose, receiptState]);

  // The box is ready to type in. On a phone this would open the keyboard over the answer, so not there.
  useEffect(() => {
    if (window.matchMedia?.("(max-width: 767px)").matches) return;
    inputRef.current?.focus();
  }, []);

  const latestTurn = turns.length > 0 ? turns[turns.length - 1] : null;
  const liveAnnouncement = latestTurn ? latestTurn.blocks.map(b => b.plain).join(" ") : "";

  const handleAction = (d: Do) => {
    if (d.kind === "ask") {
      onAsk(d.text);
    } else if (d.kind === "focus") {
      inputRef.current?.focus();
    } else if (d.kind === "open") {
      onNavigate?.(d.href, d.card);
    } else if (d.kind === "react") {
      onReact?.(d);
    } else if (d.kind === "sheet") {
      onOpenSheet?.(d.sheet);
    } else if (d.kind === "receipt") {
      setReceiptState({ id: d.id, data: null, loading: true, error: null, savingPdf: false });
      void getReceipt(d.id)
        .then(data => setReceiptState(prev => (prev && prev.id === d.id ? { ...prev, data, loading: false } : prev)))
        .catch(() => setReceiptState(prev => (prev && prev.id === d.id ? { ...prev, loading: false, error: copy.receiptFailed } : prev)));
    }
  };

  const handleSavePdf = (id: string) => {
    setReceiptState(prev => (prev && prev.id === id ? { ...prev, savingPdf: true } : prev));
    void saveReceiptPdf(id)
      .then(file => {
        if (file instanceof Blob) download(file, "mira-working.pdf");
      })
      .catch(() => setReceiptState(prev => (prev && prev.id === id ? { ...prev, error: copy.receiptFailed } : prev)))
      .finally(() => setReceiptState(prev => (prev && prev.id === id ? { ...prev, savingPdf: false } : prev)));
  };

  const handleSend = (text: string) => {
    setDraft("");
    onAsk(text);
  };

  const content = (
    <div className="mira-shot mira-app">
      <div className="mira-stage">
        <Highlight card={highlight} />
        <aside className="mira-mp mira-nw" aria-label={copy.panelAriaLabel}>
          <PanelHeader
            language={language}
            testVersion={latestTurn?.test_version ?? false}
            onNewChat={onNewChat}
            onClose={onClose}
          />
          <ContextChips chips={chips} language={language} />
          <div className="mira-body">
            <div aria-live="polite" className="mira-vh">
              {liveAnnouncement}
            </div>
            {scopeNotice && <p className="mira-sm">{scopeNotice}</p>}
            {consentNeeded ? (
              <div className="mira-miss">
                <p>{copy.consentNeededText}</p>
                <div className="mira-lgb">
                  <button type="button" className="mira-pl mira-s" onClick={onOpenPrivacy}>
                    {copy.consentNeededLink}
                  </button>
                </div>
              </div>
            ) : turns.length === 0 && !streaming && !pendingQuestion ? (
              <StartView
                language={language}
                userName={status?.name || "there"}
                briefing={briefing}
                suggestions={suggestions}
                onAsk={q => onAsk(q)}
                onBriefingRow={row => handleAction(row.actions?.[0]?.do ?? { kind: "ask", text: row.label })}
              />
            ) : (
              <>
                {turns.map((turn, index) => (
                  turn.route === "model" ? (
                    <Talk key={index} turns={[turn]} onAction={handleAction} />
                  ) : (
                    // By place, not by id: an answer that replaces another keeps its slider and its focus.
                    <div key={index} className="mira-turn">
                      <div className="mira-qq">{turn.question}</div>
                      <AnswerBlocks
                        blocks={turn.blocks}
                        onAction={handleAction}
                        busy={streaming && pendingQuestion !== null}
                        onAgain={again => onAsk(turn.question, { ...again, replace: turn.id })}
                      />
                      {turn.id !== "briefing" && <Feedback key={turn.id} turnId={turn.id} language={language} />}
                    </div>
                  )
                ))}
                {(streaming || streamError) && pendingQuestion && (
                  <div className="mira-turn">
                    <div className="mira-qq">{pendingQuestion}</div>
                    {streaming && <StepsLine steps={steps} />}
                    {streamError && (
                      <>
                        <div className="mira-miss">{streamError.text}</div>
                        {streamError.retry && <div className="mira-lgb">
                          <button type="button" className="mira-pl mira-s" onClick={onRetry}>
                            {copy.tryAgain}
                          </button>
                        </div>}
                      </>
                    )}
                  </div>
                )}
              </>
            )}
          </div>
          <Composer
            language={language}
            value={draft}
            placeholder={turns.length > 0 ? copy.followUpPlaceholder : copy.askPlaceholder}
            quickMode={status?.mode === "quick"}
            streaming={streaming}
            inputRef={inputRef}
            onChange={setDraft}
            onSend={handleSend}
            onStop={onStop}
          />
        </aside>
        {receiptState && (
          <ReceiptSheet
            receipt={receiptState.data}
            loading={receiptState.loading}
            error={receiptState.error}
            language={language}
            savingPdf={receiptState.savingPdf}
            onSavePdf={handleSavePdf}
            onClose={() => setReceiptState(null)}
          />
        )}
      </div>
    </div>
  );

  return typeof document !== "undefined" ? createPortal(content, document.body) : content;
}
