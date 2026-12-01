import { useMemo, useSyncExternalStore } from "react";
import { getToken } from "@/features/auth/session";
import { getFreshness } from "./api";
import type { FreshnessState } from "./types";

interface Store {
  subscribe(listener: () => void): () => void;
  snapshot(): FreshnessState;
}
const stores = new Map<string | null, Store>();
function getStore(session: string | null): Store {
  const existing = stores.get(session);
  if (existing) return existing;
  const listeners = new Set<() => void>();
  let version = 0;
  let started = false;
  const publish = (patch: Partial<FreshnessState>) => {
    state = { ...state, ...patch };
    listeners.forEach(listener => listener());
  };
  const refresh = async () => {
    if (session === null) return;
    const request = ++version;
    started = true;
    try {
      const data = await getFreshness();
      if (request === version) publish({ data, status: "ready" });
    } catch {
      if (request === version) publish({ status: "error" });
    }
  };
  let state: FreshnessState = { data: null, status: session === null ? "ready" : "loading", reload: () => { void refresh(); } };
  const store: Store = {
    snapshot: () => state,
    subscribe: listener => {
      listeners.add(listener);
      stores.set(session, store);
      if (!started) void refresh();
      return () => {
        listeners.delete(listener);
        if (!listeners.size) {
          if (stores.get(session) === store) stores.delete(session);
          version += 1;
          started = false;
        }
      };
    },
  };
  stores.set(session, store);
  return store;
}
export function useFreshness(): FreshnessState {
  const session = getToken();
  const store = useMemo(() => getStore(session), [session]);
  return useSyncExternalStore(store.subscribe, store.snapshot, store.snapshot);
}
