import { useSyncExternalStore } from "react";
import { paths } from "@/shell/nav/paths";
import { COMPARE_MAX, normaliseCompareIds } from "./compareIds";

export const COMPARE_TRAY_STORAGE_KEY = "unifolio.explore.compareTray";
export type CompareAddResult = "added" | "duplicate" | "full";
export interface CompareTray {
  ids: readonly string[]; count: number; max: 3; full: boolean;
  has: (id: string) => boolean; add: (id: string) => CompareAddResult;
  remove: (id: string) => void; replace: (ids: readonly string[]) => void;
  clear: () => void; href: string | null;
}

const listeners = new Set<() => void>();
let initialised = false;
function readStored(): string[] {
  try {
    const stored: unknown = JSON.parse(window.sessionStorage.getItem(COMPARE_TRAY_STORAGE_KEY) ?? "[]");
    return Array.isArray(stored) && stored.every((id): id is string => typeof id === "string")
      ? normaliseCompareIds(stored).slice(0, COMPARE_MAX) : [];
  } catch { return []; }
}
function snapshot(ids: readonly string[]): CompareTray {
  return { ids, count: ids.length, max: COMPARE_MAX, full: ids.length === COMPARE_MAX,
    has: id => ids.includes(id.trim()), add, remove, replace, clear,
    href: ids.length >= 2 ? paths.explore.compare(ids) : null,
  };
}
const emptySnapshot = snapshot([]);
let current = emptySnapshot;
function getSnapshot(): CompareTray {
  if (!initialised) { current = snapshot(readStored()); initialised = true; }
  return current;
}
function publish(ids: readonly string[]) {
  const previous = getSnapshot().ids;
  if (ids.length === previous.length && ids.every((id, index) => id === previous[index])) return;
  current = snapshot(ids);
  try { window.sessionStorage.setItem(COMPARE_TRAY_STORAGE_KEY, JSON.stringify(ids)); } catch { /* keep working in memory */ }
  listeners.forEach(listener => listener());
}
function add(id: string): CompareAddResult {
  const ids = getSnapshot().ids;
  id = id.trim();
  // Blank ids are ignored as duplicate to avoid a fourth result value.
  if (!id || ids.includes(id)) return "duplicate";
  if (ids.length === COMPARE_MAX) return "full";
  publish([...ids, id]); return "added";
}
function remove(id: string) { publish(getSnapshot().ids.filter(item => item !== id.trim())); }
function replace(ids: readonly string[]) { publish(normaliseCompareIds(ids).slice(0, COMPARE_MAX)); }
function clear() {
  publish([]);
  try { window.sessionStorage.removeItem(COMPARE_TRAY_STORAGE_KEY); } catch { /* keep working in memory */ }
}
function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}
export function useCompareTray(): CompareTray {
  return useSyncExternalStore(subscribe, getSnapshot, () => emptySnapshot);
}
export function resetCompareTrayForTests(options: { rereadStorage?: boolean } = {}): void {
  initialised = !options.rereadStorage;
  current = emptySnapshot;
  if (!options.rereadStorage) {
    try { window.sessionStorage.removeItem(COMPARE_TRAY_STORAGE_KEY); } catch { /* ignore blocked storage */ }
  }
  listeners.forEach(listener => listener());
}
/** Logout hook: nothing the signed-out person picked may reach the next sign-in (memory and sessionStorage). */
export function clearCompareTray(): void { clear(); }
