import { useEffect, useRef, useState } from "react";
import { AnswerBlocks } from "../AnswerBlocks";
import { MIRA_COPY } from "../copy";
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
  onAction?: (d: Do) => void;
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
  onAction,
  onRetry,
  onEnd,
  jobs,
}: VoiceChatProps) {
  const copy = MIRA_COPY[language];
  const [speaking, setSpeaking] = useState(false);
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

  return (
    <>
      <div className="mira-look">{copy.voiceChatBanner}</div>
      <div className="mira-body">
        {turns.map((turn, index) => (
          <div key={index} className="mira-turn">
            <div className="mira-qq">{turn.question}</div>
            <AnswerBlocks
              blocks={turn.blocks}
              language={language}
              onAction={onAction}
              {...jobs}
            />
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
