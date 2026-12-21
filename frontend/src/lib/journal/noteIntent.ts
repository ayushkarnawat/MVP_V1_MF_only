import { useSyncExternalStore } from "react";

export type EntrySource = "journal" | "topbar" | "fund_page" | "row_menu" | "transaction" | "import" | "overlap" | "xray" | "tax" | "what_if" | "folio_health" | "contact" | "suggestion" | "review";
type JsonValue = string | number | boolean | null | JsonValue[] | { [key: string]: JsonValue };
interface EditorNode { type: string; text?: string; attrs?: Record<string, JsonValue>; content?: EditorNode[] }
export interface NotePrefill {
  typeKey?: string; title?: string; links: { kind: string; targetId: string; label: string }[];
  factsBlock?: EditorNode; eventId?: string; source: EntrySource;
}
const eventName = "unifolio:journal-note";
let current: NotePrefill | null = null;
export function openNote(prefill: NotePrefill): void {
  current = prefill;
  window.dispatchEvent(new CustomEvent<NotePrefill>(eventName, { detail: prefill }));
}
function subscribe(changed: () => void): () => void {
  const receive = (event: Event) => {
    if (!(event instanceof CustomEvent)) return;
    current = (event as CustomEvent<NotePrefill | null>).detail;
    changed();
  };
  window.addEventListener(eventName, receive);
  return () => window.removeEventListener(eventName, receive);
}
function close(): void {
  current = null;
  window.dispatchEvent(new CustomEvent<null>(eventName, { detail: null }));
}
const snapshot = () => current;
const serverSnapshot = () => null;
export function useNoteIntent(): { prefill: NotePrefill | null; close: () => void } {
  const prefill = useSyncExternalStore(subscribe, snapshot, serverSnapshot);
  return { prefill, close };
}
