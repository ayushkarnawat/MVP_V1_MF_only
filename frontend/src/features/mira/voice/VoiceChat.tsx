import { useEffect, useRef, useState } from "react";
import { AnswerBlocks } from "../AnswerBlocks";
import { MIRA_COPY } from "../copy";
import type { Do, Lang, Turn } from "../types";
import { DEFAULT_WAVE_HEIGHTS } from "./Heard";
import { speakAnswer, stopSpeaking } from "./speak";

export interface VoiceChatProps {
  language?: Lang;
  turns: Turn[];
  listening?: boolean;
  onAction?: (d: Do) => void;
  onEnd: () => void;
  onAsk?: (text: string) => void;
}

export function VoiceChat({
  language = "en",
  turns,
  listening = true,
  onAction,
  onEnd,
}: VoiceChatProps) {
  const copy = MIRA_COPY[language];
  const [speaking, setSpeaking] = useState(false);
  const lastSpokenIdRef = useRef<string | null>(null);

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

  const latestTurn = turns.length > 0 ? turns[turns.length - 1] : null;

  useEffect(() => {
    if (!latestTurn || latestTurn.id === lastSpokenIdRef.current) return;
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
  }, [latestTurn, language]);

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
