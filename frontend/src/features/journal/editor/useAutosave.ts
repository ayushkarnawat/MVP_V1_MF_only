import { useEffect, useRef, useState } from "react";
import { ApiError } from "../../../lib/apiClient";
import { updateNote } from "../api";
import type { EditorNode, JournalNote, NoteChanges, NoteUpdate, SaveState } from "../types";
interface AutosaveOptions {
  noteId: string; changes: NoteChanges; version: number;
  save?: (id: string, changes: NoteUpdate) => Promise<JournalNote>;
}
interface CachedDraft { changes: NoteChanges; expected_version: number }
function hasContent(node: EditorNode | undefined): boolean {
  return !!node && (!!node.text?.trim() || ["fundBlock", "factsBlock", "attachment", "mention"].includes(node.type) || !!node.content?.some(hasContent));
}
function empty(changes: NoteChanges): boolean {
  return changes.title !== undefined && !changes.title.trim() && changes.body_doc !== undefined && !hasContent(changes.body_doc);
}
export function useAutosave({ noteId, changes, version, save = updateNote }: AutosaveOptions) {
  const [state, setState] = useState<SaveState>("saved");
  const [conflict, setConflict] = useState<JournalNote | null>(null);
  const [recoveredDraft, setRecoveredDraft] = useState<NoteChanges | null>(null);
  const latest = useRef({ changes, version, save });
  latest.current = { changes, version, save };
  const dispatch = useRef<() => void>(() => {});
  const retryRef = useRef<() => void>(() => {});
  const signature = JSON.stringify(changes);
  useEffect(() => {
    const key = `journal-draft:${noteId}`;
    let active = true, saving = false, blocked = false, recovered = false, revision = 0;
    let saved = JSON.stringify(latest.current.changes);
    let expectedVersion = latest.current.version;
    let pending: NoteChanges | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    setState("saved"); setConflict(null); setRecoveredDraft(null);
    const persist = () => {
      try {
        if (pending) localStorage.setItem(key, JSON.stringify({ changes: pending, expected_version: expectedVersion }));
        else localStorage.removeItem(key);
      } catch { /* Storage may be unavailable; the in-memory edit still saves. */ }
    };
    const schedule = () => {
      clearTimeout(timer);
      if (active && !blocked && pending) timer = setTimeout(() => { void send(); }, 1000);
    };
    const send = async () => {
      if (!active || saving || blocked || !pending) return;
      if (!navigator.onLine) { persist(); setState("offline"); return; }
      const outgoing = pending, sendingRevision = revision;
      saving = true; setState("saving");
      let again = false;
      try {
        const result = await latest.current.save(noteId, { ...outgoing, expected_version: expectedVersion });
        if (!active) return;
        expectedVersion = result.version;
        saved = JSON.stringify(outgoing);
        if (revision === sendingRevision) pending = null;
        persist();
        setState(pending ? "pending" : "saved");
        setRecoveredDraft(null);
        again = pending !== null;
      } catch (error) {
        if (!active) return;
        persist();
        if (error instanceof ApiError && error.status === 409) {
          blocked = true;
          const payload = error.payload as { current?: JournalNote } | null;
          setConflict(payload?.current ?? null); setState("conflict");
        } else setState(!navigator.onLine || error instanceof TypeError ? "offline" : "error");
      } finally {
        saving = false;
        if (again) schedule();
      }
    };
    try {
      const raw = localStorage.getItem(key);
      const cached = raw ? JSON.parse(raw) as CachedDraft : null;
      if (cached && Number.isInteger(cached.expected_version) && cached.changes && typeof cached.changes === "object" && (!cached.changes.body_doc || cached.changes.body_doc.type === "doc") && !empty(cached.changes)) {
        pending = cached.changes; expectedVersion = cached.expected_version; recovered = true;
        setRecoveredDraft(pending); setState(navigator.onLine ? "pending" : "offline");
        schedule();
      }
    } catch { /* A malformed or inaccessible local draft must not prevent editing. */ }
    dispatch.current = () => {
      const next = latest.current.changes;
      if (JSON.stringify(next) === saved && !saving) {
        if (pending && JSON.stringify(pending) !== saved && !recovered) {
          pending = null; clearTimeout(timer); persist(); setState("saved");
        }
        return;
      }
      revision++; recovered = false;
      pending = empty(next) ? null : next;
      persist();
      if (!blocked) setState(pending ? "pending" : "saved");
      schedule();
    };
    retryRef.current = schedule;
    const online = () => schedule();
    window.addEventListener("online", online);
    return () => { active = false; clearTimeout(timer); window.removeEventListener("online", online); };
  }, [noteId]);
  useEffect(() => { dispatch.current(); }, [noteId, signature]);
  return { state, conflict, recoveredDraft, retry: () => retryRef.current() };
}
