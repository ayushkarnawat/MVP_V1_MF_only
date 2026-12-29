export const MAX_RECORDING_MS = 30_000;

export type RecorderErrorKind = "denied" | "unsupported" | "failed";

export interface RecordingSession {
  stop: () => void;
  cancel: () => void;
}

export async function startRecording(handlers: {
  onStop: (blob: Blob) => void;
  onError: (kind: RecorderErrorKind) => void;
}): Promise<RecordingSession | null> {
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    handlers.onError("unsupported");
    return null;
  }

  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (err) {
    const name = (err as { name?: string } | null)?.name ?? "";   // a DOMException is not an Error everywhere
    if (name === "NotAllowedError" || name === "PermissionDeniedError") {
      handlers.onError("denied");
    } else {
      handlers.onError("failed");
    }
    return null;
  }

  const chunks: Blob[] = [];
  const recorder = new MediaRecorder(stream);
  let cancelled = false;
  let stopped = false;

  const cleanupTracks = () => {
    stream.getTracks().forEach(t => t.stop());
  };

  const timer = setTimeout(() => {
    if (recorder.state === "recording") {
      recorder.stop();
    }
  }, MAX_RECORDING_MS);

  recorder.ondataavailable = (e: BlobEvent) => {
    if (e.data && e.data.size > 0) {
      chunks.push(e.data);
    }
  };

  recorder.onstop = () => {
    clearTimeout(timer);
    cleanupTracks();
    if (stopped || cancelled) return;
    stopped = true;
    const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
    handlers.onStop(blob);
  };

  recorder.onerror = () => {
    clearTimeout(timer);
    cleanupTracks();
    if (!cancelled && !stopped) {
      stopped = true;
      handlers.onError("failed");
    }
  };

  recorder.start();

  return {
    stop: () => {
      if (recorder.state === "recording") {
        recorder.stop();
      }
    },
    cancel: () => {
      cancelled = true;
      clearTimeout(timer);
      if (recorder.state === "recording") {
        recorder.stop();
      } else {
        cleanupTracks();
      }
    },
  };
}
