import { useEffect, useSyncExternalStore } from "react";
import { deleteWatchlist, getWatchlist, putWatchlist } from "./api";
import { exploreWatchlistCopy } from "./exploreCopy";
import type { WatchlistRow } from "./types";
import type { UseWatchlistResult } from "./useWatchlist.props";
import { useExploreScope } from "./useExploreScope";

type WatchlistStatus = UseWatchlistResult["status"];

interface WatchlistState {
  status: WatchlistStatus;
  rows: WatchlistRow[];
  error: string | null;
}

const INITIAL_STATE: WatchlistState = { status: "loading", rows: [], error: null };

const listeners = new Set<() => void>();
let state: WatchlistState = INITIAL_STATE;
let loaded = false;
// Bumped by every write and by the store reset. A read only lands if no newer
// write (or reset) started after it, so a slow read cannot overwrite a fresher
// optimistic change or leak into the next session.
let epoch = 0;
let readController: AbortController | null = null;
// Scope of the GET reads (member id or "family"); writes are not scoped.
let storeScope = "family";

function emit() {
  for (const listener of listeners) {
    listener();
  }
}

function setState(next: Partial<WatchlistState>) {
  state = { ...state, ...next };
  emit();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
    // Last subscriber gone (e.g. logout without reload): drop the cached list
    // so the next mount reads fresh instead of showing the previous user's rows.
    if (listeners.size === 0) {
      loaded = false;
      epoch += 1;
      readController?.abort();
      readController = null;
      storeScope = "family";
      state = INITIAL_STATE;
    }
  };
}

function getSnapshot(): WatchlistState {
  return state;
}

function isUnavailable(value: unknown): value is { status: "unavailable" } {
  return (
    typeof value === "object" &&
    value !== null &&
    "status" in value &&
    (value as { status?: unknown }).status === "unavailable"
  );
}

async function fetchWatchlist(): Promise<void> {
  const startedAt = epoch;
  readController?.abort();
  const controller = new AbortController();
  readController = controller;
  try {
    const result = await getWatchlist(controller.signal, storeScope);
    if (startedAt !== epoch || controller.signal.aborted) return;
    if (isUnavailable(result)) {
      setState({ status: "unavailable", rows: [], error: null });
      return;
    }
    setState({ status: "ready", rows: result.rows, error: null });
  } catch {
    if (startedAt !== epoch || controller.signal.aborted) return;
    setState({ status: "error", rows: [], error: null });
  } finally {
    if (readController === controller) readController = null;
  }
}

function beginWrite(): number {
  epoch += 1;
  readController?.abort();
  readController = null;
  return epoch;
}

async function writeThenReread(
  write: () => Promise<unknown>,
  prevRows: WatchlistRow[],
): Promise<void> {
  const startedAt = beginWrite();
  try {
    await write();
    const fresh = await getWatchlist(undefined, storeScope);
    if (startedAt !== epoch) return;
    if (isUnavailable(fresh)) {
      setState({ status: "unavailable", rows: [], error: null });
      return;
    }
    setState({ status: "ready", rows: fresh.rows, error: null });
  } catch {
    if (startedAt !== epoch) return;
    setState({ rows: prevRows, error: exploreWatchlistCopy.error });
  }
}

function ensureLoaded() {
  if (loaded) return;
  loaded = true;
  void fetchWatchlist();
}

function retry() {
  loaded = true;
  setState({ status: "loading", error: null });
  void fetchWatchlist();
}

function optimisticRow(schemeId: string, alerts?: boolean): WatchlistRow {
  return {
    scheme_id: schemeId,
    added_at: new Date().toISOString(),
    alerts: alerts ?? true,
    held: false,
    name: "",
    amc_name: "",
    category: null,
    plan: null,
    nav: null,
    nav_date: null,
    return_1y_pct: null,
    return_3y_pct: null,
    cost: null,
    what_changed: [],
    data_flags: [],
  };
}

async function add(schemeId: string, alerts?: boolean): Promise<void> {
  const prevRows = state.rows;
  const exists = prevRows.some((row) => row.scheme_id === schemeId);
  const nextRows = exists
    ? prevRows.map((row) =>
        row.scheme_id === schemeId && alerts !== undefined ? { ...row, alerts } : row,
      )
    : [optimisticRow(schemeId, alerts), ...prevRows];

  setState({ rows: nextRows, error: null });
  await writeThenReread(() => putWatchlist(schemeId, alerts), prevRows);
}

async function remove(schemeId: string): Promise<void> {
  const prevRows = state.rows;
  const nextRows = prevRows.filter((row) => row.scheme_id !== schemeId);
  setState({ rows: nextRows, error: null });
  await writeThenReread(() => deleteWatchlist(schemeId), prevRows);
}

async function setAlerts(schemeId: string, alerts: boolean): Promise<void> {
  const prevRows = state.rows;
  const nextRows = prevRows.map((row) =>
    row.scheme_id === schemeId ? { ...row, alerts } : row,
  );
  setState({ rows: nextRows, error: null });
  await writeThenReread(() => putWatchlist(schemeId, alerts), prevRows);
}

export function useWatchlist(): UseWatchlistResult {
  const snapshot = useSyncExternalStore(subscribe, getSnapshot, getSnapshot);
  const scope = useExploreScope();

  useEffect(() => {
    if (scope !== storeScope) {
      // The scope changed under a loaded list: drop it and read again for the new scope.
      storeScope = scope;
      loaded = false;
      epoch += 1;
      readController?.abort();
      readController = null;
      state = INITIAL_STATE;
      emit();
    }
    ensureLoaded();
  }, [scope]);

  return {
    status: snapshot.status,
    rows: snapshot.rows,
    has: (schemeId: string) => snapshot.rows.some((row) => row.scheme_id === schemeId),
    add,
    remove,
    setAlerts,
    error: snapshot.error,
    retry,
  };
}
