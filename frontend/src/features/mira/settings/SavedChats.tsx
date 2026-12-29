import { useEffect, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "../copy";
import { deleteAllThreads, deleteThread, listThreads, type Thread } from "../miraApi";
import type { Lang } from "../types";

export interface SavedChatsProps {
  language?: Lang;
  enabled: boolean;
  retentionDays: 30 | 90 | 365;
  busy?: boolean;
  onToggle: (next: boolean) => Promise<void>;
  onChangeRetention: (days: 30 | 90 | 365) => Promise<void>;
  onError: (msg: string) => void;
  onSaved: (msg: string) => void;
}

function errorMessage(err: unknown, fallback: string): string {
  if (err instanceof ApiError) {
    const msg = (err.payload as { message?: string } | null)?.message;
    if (msg) return msg;
  }
  return fallback;
}

export function SavedChats({
  language = "en",
  enabled,
  retentionDays,
  busy = false,
  onToggle,
  onChangeRetention,
  onError,
  onSaved,
}: SavedChatsProps) {
  const copy = MIRA_COPY[language];
  const [threads, setThreads] = useState<Thread[]>([]);
  const [actionBusy, setActionBusy] = useState(false);

  useEffect(() => {
    if (!enabled) {
      setThreads([]);
      return;
    }
    const controller = new AbortController();
    listThreads(controller.signal)
      .then(items => {
        if (!controller.signal.aborted) setThreads(items);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        onError(errorMessage(err, copy.streamFailedText));
      });
    return () => controller.abort();
  }, [enabled, copy.streamFailedText, onError]);

  const handleDeleteOne = async (id: string) => {
    if (actionBusy || busy) return;
    setActionBusy(true);
    try {
      await deleteThread(id);
      setThreads(prev => prev.filter(t => t.id !== id));
      onSaved(copy.saved);
    } catch (err) {
      onError(errorMessage(err, copy.streamFailedText));
    } finally {
      setActionBusy(false);
    }
  };

  const handleDeleteAll = async () => {
    if (actionBusy || busy) return;
    setActionBusy(true);
    try {
      await deleteAllThreads();
      setThreads([]);
      onSaved(copy.saved);
    } catch (err) {
      onError(errorMessage(err, copy.streamFailedText));
    } finally {
      setActionBusy(false);
    }
  };

  const retentionOptions: { days: 30 | 90 | 365; label: string }[] = [
    { days: 30, label: copy.days30 },
    { days: 90, label: copy.days90 },
    { days: 365, label: copy.year1 },
  ];

  return (
    <div>
      <div className="mira-rw">
        <span>
          {copy.saveMyChats}
          <small>{copy.saveMyChatsSub}</small>
        </span>
        <button
          type="button"
          role="switch"
          aria-checked={enabled}
          aria-label={copy.saveMyChats}
          className={`mira-tg${enabled ? " mira-on" : ""}`}
          style={{ border: 0, padding: 0 }}
          disabled={busy || actionBusy}
          onClick={() => void onToggle(!enabled)}
        />
      </div>
      {enabled && (
        <>
          <div className="mira-rw">
            <span>{copy.keepThemFor}</span>
          </div>
          <div className="mira-lgb" style={{ margin: "0 0 8px" }}>
            {retentionOptions.map(opt => (
              <button
                key={opt.days}
                type="button"
                className={`mira-pl${retentionDays === opt.days ? " mira-s" : ""}`}
                disabled={busy || actionBusy}
                onClick={() => void onChangeRetention(opt.days)}
              >
                {opt.label}
              </button>
            ))}
          </div>
          {threads.length === 0 ? (
            <p className="mira-sm">{copy.noSavedChats}</p>
          ) : (
            threads.map(thread => (
              <div key={thread.id} className="mira-rw">
                <span>
                  {thread.title}
                  <small>{thread.last_turn_at}</small>
                </span>
                <button
                  type="button"
                  className="mira-pl"
                  disabled={busy || actionBusy}
                  onClick={() => void handleDeleteOne(thread.id)}
                >
                  {copy.memoryDelete}
                </button>
              </div>
            ))
          )}
          <div className="mira-foot" style={{ marginTop: 8 }}>
            <span className="mira-chk">{copy.savedChatsOffNote}</span>
            {threads.length > 0 && (
              <button
                type="button"
                className="mira-pl"
                disabled={busy || actionBusy}
                onClick={() => void handleDeleteAll()}
              >
                {copy.deleteAllChats}
              </button>
            )}
          </div>
        </>
      )}
    </div>
  );
}
