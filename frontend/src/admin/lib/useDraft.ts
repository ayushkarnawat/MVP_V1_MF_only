import { useCallback, useState } from "react";

const memory = new Map<string, string>();
function read(key: string): string {
  try { return window.sessionStorage.getItem(key) ?? memory.get(key) ?? ""; }
  catch { return memory.get(key) ?? ""; }
}
export function useDraft(key: string): [string, (v: string) => void, () => void] {
  const [draft, setDraft] = useState(() => ({ key, value: read(key) }));
  if (draft.key !== key) setDraft({ key, value: read(key) });
  const save = useCallback((value: string) => {
    memory.set(key, value);
    try { window.sessionStorage.setItem(key, value); } catch { /* Keep the in-memory draft. */ }
    setDraft({ key, value });
  }, [key]);
  const clear = useCallback(() => {
    memory.delete(key);
    try { window.sessionStorage.removeItem(key); } catch { /* Storage can be unavailable. */ }
    setDraft({ key, value: "" });
  }, [key]);
  return [draft.value, save, clear];
}
