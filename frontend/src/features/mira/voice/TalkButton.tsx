import { useCallback, useEffect, useRef, useState, type MutableRefObject } from "react";
import { MIRA_COPY } from "../copy";
import { MicIcon } from "../Icons";
import type { Lang } from "../types";
import { type RecordingSession, startRecording } from "./recorder";

export interface TalkButtonProps {
  language?: Lang;
  disabled?: boolean;
  staticMode?: boolean;
  cancelRef?: MutableRefObject<(() => void) | null>;
  onRecordingChange?: (recording: boolean) => void;
  onRecorded?: (blob: Blob) => void;
  onDenied?: () => void;
  /** The permission for voice is still missing: a press asks for it and records nothing. */
  onAskFirst?: () => void;
  onError?: () => void;
}

export function TalkButton({
  language = "en",
  disabled = false,
  staticMode = false,
  cancelRef,
  onRecordingChange,
  onRecorded,
  onDenied,
  onAskFirst,
  onError,
}: TalkButtonProps) {
  const copy = MIRA_COPY[language];
  const [recording, setRecording] = useState(false);
  const sessionRef = useRef<RecordingSession | null>(null);
  const pendingAbortRef = useRef<AbortController | null>(null);
  const pressStartRef = useRef<number | null>(null);
  const holdModeRef = useRef(false);
  const skipNextClickRef = useRef(false);

  const setRec = useCallback((next: boolean) => {
    setRecording(next);
    onRecordingChange?.(next);
  }, [onRecordingChange]);

  const cancel = useCallback(() => {
    pendingAbortRef.current?.abort();
    pendingAbortRef.current = null;
    sessionRef.current?.cancel();
    sessionRef.current = null;
    setRec(false);
  }, [setRec]);

  useEffect(() => {
    if (cancelRef) cancelRef.current = cancel;
    return () => {
      if (cancelRef) cancelRef.current = null;
      cancel();
    };
  }, [cancelRef, cancel]);

  if (staticMode) {
    return (
      <span className="mira-micb">
        <MicIcon />
      </span>
    );
  }

  if (onAskFirst) {
    return (
      <button type="button" className="mira-micb" disabled={disabled} aria-label={copy.talkAriaLabel} onClick={onAskFirst}>
        <MicIcon />
      </button>
    );
  }

  const begin = async () => {
    if (disabled || recording || pendingAbortRef.current) return;
    const ac = new AbortController();
    pendingAbortRef.current = ac;
    setRec(true);
    const session = await startRecording({
      signal: ac.signal,
      onStop: blob => {
        sessionRef.current = null;
        setRec(false);
        onRecorded?.(blob);
      },
      onError: kind => {
        sessionRef.current = null;
        setRec(false);
        if (kind === "denied") onDenied?.();
        else onError?.();
      },
    });
    if (pendingAbortRef.current === ac) {
      pendingAbortRef.current = null;
    }
    if (!session) {
      setRec(false);
      return;
    }
    if (ac.signal.aborted) {
      session.cancel();
      setRec(false);
      return;
    }
    sessionRef.current = session;
  };

  const finish = () => {
    if (pendingAbortRef.current) {
      pendingAbortRef.current.abort();
      pendingAbortRef.current = null;
      setRec(false);
    } else if (sessionRef.current) {
      sessionRef.current.stop();
    } else {
      setRec(false);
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
      onPointerCancel={() => {
        // The phone took the touch for a scroll or a menu. Nothing is recorded and nothing is sent.
        holdModeRef.current = false;
        pressStartRef.current = null;
        cancel();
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
