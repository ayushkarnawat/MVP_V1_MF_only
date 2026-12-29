import { useState } from "react";
import { ApiError } from "@/lib/apiClient";
import { MIRA_COPY } from "../copy";
import { changeMemory, deleteMemory, type Memory } from "../miraApi";
import type { Lang } from "../types";

export interface MemoriesProps {
  language?: Lang;
  memories: Memory[];
  onChanged: (next: Memory[]) => void;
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

export function Memories({
  language = "en",
  memories,
  onChanged,
  onError,
  onSaved,
}: MemoriesProps) {
  const copy = MIRA_COPY[language];
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const handleSave = async (id: string) => {
    const trimmed = draft.trim();
    if (!trimmed || busyId) return;
    setBusyId(id);
    try {
      await changeMemory(id, trimmed);
      onChanged(memories.map(m => (m.id === id ? { ...m, text: trimmed } : m)));
      setEditingId(null);
      onSaved(copy.memoryUpdatedToast);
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
      await deleteMemory(id);
      onChanged(memories.filter(m => m.id !== id));
      onSaved(copy.memoryForgottenToast);
    } catch (err) {
      onError(errorMessage(err, copy.streamFailedText));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <>
      {memories.map(memory => (
        <div key={memory.id} className="mira-rw">
          {editingId === memory.id ? (
            <form
              style={{ display: "flex", gap: 8, width: "100%", alignItems: "center" }}
              onSubmit={e => {
                e.preventDefault();
                void handleSave(memory.id);
              }}
            >
              <input
                aria-label={copy.memoryChangeLabel}
                value={draft}
                maxLength={200}
                onChange={e => setDraft(e.target.value)}
                style={{ flex: 1, minWidth: 0, padding: "4px 8px", borderRadius: 8, border: "1px solid var(--mira-ln2)" }}
              />
              <button type="submit" className="mira-pl mira-s" disabled={busyId === memory.id}>
                {copy.memorySave}
              </button>
              <button type="button" className="mira-pl" onClick={() => setEditingId(null)}>
                {copy.cancel}
              </button>
            </form>
          ) : (
            <>
              <span>{memory.text}</span>
              <span className="mira-q">
                <button
                  type="button"
                  className="mira-pl"
                  style={{ border: 0, padding: 0 }}
                  disabled={busyId !== null}
                  onClick={() => {
                    setEditingId(memory.id);
                    setDraft(memory.text);
                  }}
                >
                  {copy.memoryEdit}
                </button>
                {" \u00a0·\u00a0 "}
                <button
                  type="button"
                  className="mira-pl"
                  style={{ border: 0, padding: 0 }}
                  disabled={busyId !== null}
                  onClick={() => void handleDelete(memory.id)}
                >
                  {copy.memoryDelete}
                </button>
              </span>
            </>
          )}
        </div>
      ))}
    </>
  );
}
