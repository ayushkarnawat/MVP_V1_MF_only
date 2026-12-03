import { useCallback, useState } from "react";

const memory = new Map<string, string>();

function read(key: string): string {
  if (memory.has(key)) return memory.get(key) ?? "";
  try { return window.localStorage.getItem(key) ?? ""; }
  catch { return ""; }
}

export function useSavedFilter(key: string): [string, (value: string) => void, () => void] {
  const [filter, setFilter] = useState(() => ({ key, value: read(key) }));
  if (filter.key !== key) setFilter({ key, value: read(key) });

  const save = useCallback((value: string) => {
    memory.set(key, value);
    try { window.localStorage.setItem(key, value); } catch { /* Keep the memory fallback. */ }
    setFilter({ key, value });
  }, [key]);

  const clear = useCallback(() => {
    memory.set(key, "");
    try { window.localStorage.removeItem(key); } catch { /* Keep the cleared memory fallback. */ }
    setFilter({ key, value: "" });
  }, [key]);

  return [filter.value, save, clear];
}
