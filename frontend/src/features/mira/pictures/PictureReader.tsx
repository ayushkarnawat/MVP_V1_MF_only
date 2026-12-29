import { useRef, useState, type ChangeEvent } from "react";
import { MIRA_COPY } from "../copy";
import { createJob } from "../jobsApi";
import type { Job, Lang } from "../types";
import type { OcrLine } from "./readWorker";

export interface PictureReaderProps {
  language?: Lang;
  onLinesRead: (lines: OcrLine[], readOnDevice: boolean) => void;
  onServerFallbackJob?: (job: Job) => void;
}

export function PictureReader({
  language = "en",
  onLinesRead,
  onServerFallbackJob,
}: PictureReaderProps) {
  const copy = MIRA_COPY[language];
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [busy, setBusy] = useState(false);
  const [readOnDevice, setReadOnDevice] = useState(false);
  const [pendingFallbackFile, setPendingFallbackFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || busy) return;
    setBusy(true);
    setError(null);
    setPendingFallbackFile(null);
    try {
      const { readPictureOnDevice } = await import("./readWorker");
      const lines = await readPictureOnDevice(file, language);
      setReadOnDevice(true);
      onLinesRead(lines, true);
    } catch {
      setReadOnDevice(false);
      setPendingFallbackFile(file);
    } finally {
      setBusy(false);
    }
  };

  const handleSendToServer = async () => {
    if (!pendingFallbackFile || busy) return;
    setBusy(true);
    setError(null);
    try {
      const job = await createJob({ files: [pendingFallbackFile] });
      setPendingFallbackFile(null);
      onServerFallbackJob?.(job);
    } catch {
      setError(copy.streamFailedText);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        hidden
        aria-label={copy.addPicture}
        onChange={e => void handleFileChange(e)}
      />
      <button
        type="button"
        className="mira-pl"
        disabled={busy}
        onClick={() => inputRef.current?.click()}
      >
        {busy ? copy.loading : copy.addPicture}
      </button>
      {readOnDevice && <p className="mira-sm">{copy.readOnDevice}</p>}
      <p className="mira-sm">{copy.maskingNotice}</p>
      {pendingFallbackFile && (
        <div className="mira-miss" role="alert">
          <b>{copy.cannotReadOnDevice}</b>
          <div className="mira-bt">
            <button
              type="button"
              className="mira-go"
              disabled={busy}
              onClick={() => void handleSendToServer()}
            >
              {copy.sendPictureToServer}
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => setPendingFallbackFile(null)}
            >
              {copy.cancel}
            </button>
          </div>
        </div>
      )}
      {error && (
        <div className="mira-miss" role="alert">
          {error}
        </div>
      )}
    </div>
  );
}
