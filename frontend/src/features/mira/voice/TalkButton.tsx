import { useEffect, useRef, useState } from "react";
import { MIRA_COPY } from "../copy";
import { MicIcon } from "../Icons";
import type { Lang } from "../types";
import { type RecordingSession, startRecording } from "./recorder";

export interface TalkButtonProps {
  language?: Lang;
  disabled?: boolean;
  staticMode?: boolean;
  onRecorded?: (blob: Blob) => void;
  onDenied?: () => void;
  onError?: () => void;
}

export function TalkButton({
  language = "en",
  disabled = false,
  staticMode = false,
  onRecorded,
  onDenied,
  onError,
}: TalkButtonProps) {
  const copy = MIRA_COPY[language];
  const [recording, setRecording] = useState(false);
  const sessionRef = useRef<RecordingSession | null>(null);
  const pressStartRef = useRef<number | null>(null);
  const holdModeRef = useRef(false);
  const skipNextClickRef = useRef(false);

  useEffect(() => {
    return () => {
      sessionRef.current?.cancel();
      sessionRef.current = null;
    };
  }, []);

  if (staticMode) {
    return (
      <span className="mira-micb">
        <MicIcon />
      </span>
    );
  }

  const begin = async () => {
    if (disabled || recording) return;
    setRecording(true);
    const session = await startRecording({
      onStop: blob => {
        sessionRef.current = null;
        setRecording(false);
        onRecorded?.(blob);
      },
      onError: kind => {
        sessionRef.current = null;
        setRecording(false);
        if (kind === "denied") onDenied?.();
        else onError?.();
      },
    });
    if (!session) {
      setRecording(false);
      return;
    }
    sessionRef.current = session;
  };

  const finish = () => {
    if (sessionRef.current) {
      sessionRef.current.stop();
    } else {
      setRecording(false);
    }
  };

  return (
    <button
      type="button"
      className="mira-micb"
      disabled={disabled}
      aria-label={recording ? copy.talkRecordingAriaLabel : copy.talkAriaLabel}
      aria-pressed={recording}
      onPointerDown={() => {
        if (disabled) return;
        if (!recording) {
          pressStartRef.current = Date.now();
          holdModeRef.current = true;
          void begin();
        } else {
          holdModeRef.current = false;
        }
      }}
      onPointerUp={() => {
        if (holdModeRef.current && pressStartRef.current !== null) {
          const heldMs = Date.now() - pressStartRef.current;
          holdModeRef.current = false;
          pressStartRef.current = null;
          skipNextClickRef.current = true;
          if (heldMs >= 350) {
            finish();
          }
        }
      }}
      onClick={() => {
        if (skipNextClickRef.current) {
          skipNextClickRef.current = false;
          return;
        }
        if (recording) finish();
        else void begin();
      }}
    >
      <MicIcon />
    </button>
  );
}
