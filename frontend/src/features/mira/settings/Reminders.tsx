import { useEffect, useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "../copy";
import { deleteWatch, listWatches, patchWatch, type Watch } from "../miraApi";
import type { Lang } from "../types";

export interface RemindersProps {
  language?: Lang;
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

export function Reminders({ language = "en", onError, onSaved }: RemindersProps) {
  const copy = MIRA_COPY[language];
  const [watches, setWatches] = useState<Watch[]>([]);
  const [busyId, setBusyId] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    listWatches(controller.signal)
      .then(items => {
        if (!controller.signal.aborted) setWatches(items);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        onError(errorMessage(err, copy.streamFailedText));
      });
    return () => controller.abort();
  }, [copy.streamFailedText, onError]);

  const handleToggle = async (watch: Watch) => {
    if (busyId) return;
    setBusyId(watch.id);
    try {
      const updated = await patchWatch(watch.id, { active: !watch.active });
      setWatches(prev => prev.map(w => (w.id === watch.id ? updated : w)));
      onSaved(copy.saved);
    } catch (err) {
      onError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (busyId) return;
    setBusyId(id);
    try {
      await deleteWatch(id);
      setWatches(prev => prev.filter(w => w.id !== id));
      onSaved(copy.saved);
    } catch (err) {
      onError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyId(null);
    }
  };

  if (watches.length === 0) {
    return null;
  }

  return (
    <div style={{ marginTop: 12 }}>
      <h5>{copy.remindersTitle}</h5>
      {watches.map(watch => (
        <div key={watch.id} className="mira-rw">
          <span>
            {watch.label}
            <small>{watch.condition}</small>
          </span>
          <span className="mira-q" style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button
              type="button"
              role="switch"
              aria-checked={watch.active}
              aria-label={watch.label}
              className={`mira-tg${watch.active ? " mira-on" : ""}`}
              style={{ border: 0, padding: 0 }}
              disabled={busyId !== null}
              onClick={() => void handleToggle(watch)}
            />
            <button
              type="button"
              className="mira-pl"
              style={{ border: 0, padding: 0 }}
              disabled={busyId !== null}
              onClick={() => void handleDelete(watch.id)}
            >
              {copy.memoryDelete}
            </button>
          </span>
        </div>
      ))}
    </div>
  );
}
