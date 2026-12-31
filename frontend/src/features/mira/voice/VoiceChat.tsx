import { useEffect, useRef, useState } from "react";
import { AnswerBlocks } from "../AnswerBlocks";
import type { Again } from "../blocks/Chart";
import { MIRA_COPY } from "../copy";
import { DraftCard } from "../DraftCard";
import { StepsLine } from "../StepsLine";
import type { AnswerJobs } from "../Talk";
import type { Do, Lang, Turn } from "../types";
import { DEFAULT_WAVE_HEIGHTS } from "./Heard";
import { speakAnswer, stopSpeaking } from "./speak";

export interface VoiceChatProps {
  language?: Lang;
  turns: Turn[];
  listening?: boolean;
  reading?: boolean;
  streaming?: boolean;
  steps?: string[];
  pendingQuestion?: string | null;
  streamError?: { text: string; retry: boolean } | null;
  voiceError?: string | null;
  pendingPictureAsk?: { count: number; busy: boolean } | null;
  onConfirmSendPictures?: () => void;
  onCancelSendPictures?: () => void;
  onAction?: (d: Do, at?: number, label?: string) => void;
  onAgain?: (turn: Turn, chosen: Again) => void;
  onRetry?: () => void;
  onEnd: () => void;
  onAsk?: (text: string) => void;
  jobs?: AnswerJobs;
}

export function VoiceChat({
  language = "en",
  turns,
  listening = false,
  reading = false,
  streaming = false,
  steps = [],
  pendingQuestion = null,
  streamError = null,
  voiceError = null,
  pendingPictureAsk = null,
  onConfirmSendPictures,
  onCancelSendPictures,
  onAction,
  onAgain,
  onRetry,
  onEnd,
  jobs,
}: VoiceChatProps) {
  const copy = MIRA_COPY[language];
  const [speaking, setSpeaking] = useState(false);
  const [draftCard, setDraftCard] = useState<{ at: number; title: string; text: string } | null>(null);
  const lastSpokenIdRef = useRef<string | null>(turns.length > 0 ? turns[turns.length - 1].id : null);

  useEffect(() => {
    const onVisibility = () => {
      if (document.hidden) {
        stopSpeaking();
        setSpeaking(false);
      }
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      stopSpeaking();
    };
  }, []);

  useEffect(() => {
    if (listening) {
      stopSpeaking();
      setSpeaking(false);
    }
  }, [listening]);

  const latestTurn = turns.length > 0 ? turns[turns.length - 1] : null;

  useEffect(() => {
    if (!latestTurn || latestTurn.id === lastSpokenIdRef.current) return;
    if (listening || (typeof document !== "undefined" && document.hidden)) return;
    lastSpokenIdRef.current = latestTurn.id;
    const text = latestTurn.blocks.map(b => b.plain).join(" ");
    if (!text.trim()) return;
    void speakAnswer({
      text,
      turnId: latestTurn.id,
      language: latestTurn.language ?? language,
      onStart: () => setSpeaking(true),
      onEnd: () => setSpeaking(false),
      onError: () => setSpeaking(false),
    });
  }, [latestTurn, language, listening]);

  const handleStopSpeaking = () => {
    stopSpeaking();
    setSpeaking(false);
  };

  const busy = streaming && pendingQuestion !== null;

  return (
    <>
      <div className="mira-look">{copy.voiceChatBanner}</div>
      <div className="mira-body">
        {turns.map((turn, index) => (
          <div key={index} className="mira-turn">
            {turn.question && <div className="mira-qq">{turn.question}</div>}
            <AnswerBlocks
              blocks={turn.blocks}
              language={language}
              busy={busy}
              onAgain={chosen => onAgain?.(turn, chosen)}
              onAction={(d, label) => {
                if (d.kind === "draft") {
                  setDraftCard({ at: index, title: d.title, text: d.text });
                  return;
                }
                onAction?.(d, index, label);
              }}
              {...jobs}
            />
            {draftCard?.at === index && (
              <DraftCard title={draftCard.title} text={draftCard.text} language={language} onClose={() => setDraftCard(null)} />
            )}
            {speaking && index === turns.length - 1 && (
              <div className="mira-foot">
                <button type="button" className="mira-pl" onClick={handleStopSpeaking}>
                  {copy.stopSpeaking}
                </button>
              </div>
            )}
          </div>
        ))}
        {(streaming || streamError) && pendingQuestion && (
          <div className="mira-turn">
            <div className="mira-qq">{pendingQuestion}</div>
            {streaming && <StepsLine steps={steps} />}
            {streamError && (
              <>
                <div className="mira-miss">{streamError.text}</div>
                {streamError.retry && (
                  <div className="mira-lgb">
                    <button type="button" className="mira-pl mira-s" onClick={onRetry}>
                      {copy.tryAgain}
                    </button>
                  </div>
                )}
              </>
            )}
          </div>
        )}
        {pendingPictureAsk && (
          <div className="mira-miss" role="alert">
            <b>{copy.cannotReadOnDevice}</b>
            <div className="mira-bt">
              <button
                type="button"
                className="mira-go"
                disabled={pendingPictureAsk.busy}
                onClick={onConfirmSendPictures}
              >
                {copy.sendPictureToServer}
              </button>
              <button
                type="button"
                disabled={pendingPictureAsk.busy}
                onClick={onCancelSendPictures}
              >
                {copy.cancel}
              </button>
            </div>
          </div>
        )}
        {reading && !pendingQuestion && <StepsLine steps={[copy.loading]} />}
        {voiceError && <div className="mira-miss" role="alert">{voiceError}</div>}
        <div className="mira-heard">
          <div className="mira-wv">
            {DEFAULT_WAVE_HEIGHTS.map((h, i) => (
              <i key={i} style={{ height: `${h}px` }} />
            ))}
          </div>
          <small>{listening ? copy.voiceChatListening : copy.voiceChatBanner}</small>
        </div>
        <div className="mira-foot">
          <span className="mira-chk">{copy.voiceChatDeletedNote}</span>
          <button
            className="mira-pl mira-s"
            type="button"
            onClick={() => {
              stopSpeaking();
              onEnd();
            }}
          >
            {copy.endVoiceChat}
          </button>
        </div>
      </div>
    </>
  );
}
