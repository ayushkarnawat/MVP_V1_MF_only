import { useMemo, useSyncExternalStore } from "react";
import { getToken } from "../auth/session";
import * as api from "./api";
import type { NotificationsState } from "./types";

const FOCUS_REFRESH_MS = 60_000;
interface Store {
  token: string | null;
  subscribe(listener: () => void): () => void;
  snapshot(): NotificationsState;
  refresh(): Promise<void>;
}
const stores = new Map<string, Store>();

function getStore(token: string | null, limit?: number): Store {
  const key = JSON.stringify([token, limit ?? null]);
  const existing = stores.get(key);
  if (existing) return existing;
  const listeners = new Set<() => void>();
  let generation = 0;
  let pending = false;
  let loadedAt: number | null = null;
  const publish = (patch: Partial<NotificationsState>) => {
    state = { ...state, ...patch };
    listeners.forEach(listener => listener());
  };
  const refresh = async () => {
    const version = ++generation;
    pending = true;
    try {
      const [items, { count }] = await Promise.all([api.listNotifications({ limit }), api.getUnreadCount()]);
      if (version !== generation) return;
      loadedAt = Date.now();
      publish({ items, unread: count, status: "ready" });
    } catch {
      if (version === generation) publish({ status: "error" });
    } finally {
      if (version === generation) pending = false;
    }
  };
  const refreshAccount = async () => {
    await Promise.all([...stores.values()].filter(store => store.token === token).map(store => store.refresh()));
  };
  let state: NotificationsState = {
    items: [], unread: 0, status: "loading",
    markRead: async id => { await api.markRead(id); await refreshAccount(); },
    markAllRead: async () => { await api.markAllRead(); await refreshAccount(); },
    reload: () => { void refresh(); },
  };
  const onFocus = () => {
    if (!pending && (loadedAt === null || Date.now() - loadedAt >= FOCUS_REFRESH_MS)) void refresh();
  };
  const store: Store = {
    token, snapshot: () => state, refresh,
    subscribe: listener => {
      listeners.add(listener);
      if (listeners.size === 1) {
        stores.set(key, store);
        window.addEventListener("focus", onFocus);
        if (!pending) void refresh();
      }
      return () => {
        listeners.delete(listener);
        if (listeners.size === 0) {
          window.removeEventListener("focus", onFocus);
          if (stores.get(key) === store) stores.delete(key);
          generation += 1;
          pending = false;
        }
      };
    },
  };
  stores.set(key, store);
  return store;
}

export function useNotifications(opts?: { limit?: number }): NotificationsState {
  const token = getToken();
  const limit = opts?.limit;
  const store = useMemo(() => getStore(token, limit), [token, limit]);
  return useSyncExternalStore(store.subscribe, store.snapshot, store.snapshot);
}
