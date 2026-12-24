import { useCallback, useSyncExternalStore } from "react";
import { useScope } from "../../../shell/scope/ScopeContext";
import { getToken } from "../../auth/session";
import { isPerformanceRanking } from "../other/otherLogic";
import { getAnalyticsScope, retryAnalyticsScope } from "../api";
import {
  ANALYTICS_SECTION_NAMES,
  type AnalyticsSectionName,
  type AnalyticsSectionState,
  type SectionPayload,
} from "../types";

export interface StoreState {
  sections: Partial<Record<AnalyticsSectionName, AnalyticsSectionState>>;
  recomputing: boolean;
  fetchError: string | null;
  loadedAt: number | null;
}

const EMPTY: StoreState = Object.freeze({
  sections: {},
  recomputing: false,
  fetchError: null,
  loadedAt: null,
});

const FAST_MS = 3000;
const FAST_FOR_MS = 120_000;
const SLOW_MS = 15_000;
const GIVE_UP_MS = 600_000;
const FRESH_MS = 5 * 60 * 1000;

interface CacheEntry {
  scope: string;
  state: StoreState;
  listeners: Set<() => void>;
  inFlight: Promise<void> | null;
  pollTimer: ReturnType<typeof setTimeout> | null;
  pollElapsedMs: number;
  pollSegmentStartedAt: number | null;
}

const cache = new Map<string, CacheEntry>();

function getEntryKey(scope: string): string {
  const token = getToken() ?? "";
  return `${token}|${scope}`;
}

function createEntry(scope: string): CacheEntry {
  return {
    scope,
    state: EMPTY,
    listeners: new Set(),
    inFlight: null,
    pollTimer: null,
    pollElapsedMs: 0,
    pollSegmentStartedAt: null,
  };
}

function isSettled(section?: AnalyticsSectionState): boolean {
  return Boolean(section && (section.payload !== null || section.failed_at !== null));
}

function isDocumentHidden(): boolean {
  return typeof document !== "undefined" && document.visibilityState === "hidden";
}

function getPollElapsedMs(entry: CacheEntry, now: number): number {
  if (entry.pollSegmentStartedAt === null) {
    return entry.pollElapsedMs;
  }
  return entry.pollElapsedMs + Math.max(0, now - entry.pollSegmentStartedAt);
}

function pausePollClock(entry: CacheEntry, now: number): void {
  if (entry.pollSegmentStartedAt !== null) {
    entry.pollElapsedMs += Math.max(0, now - entry.pollSegmentStartedAt);
    entry.pollSegmentStartedAt = null;
  }
}

function resetPollClock(entry: CacheEntry): void {
  entry.pollElapsedMs = 0;
  entry.pollSegmentStartedAt = null;
}

function notifyListeners(entry: CacheEntry): void {
  for (const listener of entry.listeners) {
    listener();
  }
}

function giveUp(entry: CacheEntry, now: number): void {
  if (entry.pollTimer) {
    clearTimeout(entry.pollTimer);
    entry.pollTimer = null;
  }
  resetPollClock(entry);
  const failedAt = new Date(now).toISOString();
  const sections: Partial<Record<AnalyticsSectionName, AnalyticsSectionState>> = {
    ...entry.state.sections,
  };
  for (const name of ANALYTICS_SECTION_NAMES) {
    if (!isSettled(sections[name])) {
      sections[name] = {
        payload: null,
        computed_at: null,
        failed_at: failedAt,
      };
    }
  }
  entry.state = {
    ...entry.state,
    sections,
    recomputing: false,
  };
}

function schedulePolling(entry: CacheEntry, notifyOnGiveUp = false): void {
  if (entry.pollTimer) {
    clearTimeout(entry.pollTimer);
    entry.pollTimer = null;
  }
  const hasUnsettled = ANALYTICS_SECTION_NAMES.some(
    (name) => !isSettled(entry.state.sections[name])
  );
  const shouldPoll =
    entry.listeners.size > 0 && (entry.state.recomputing || hasUnsettled);
  if (!shouldPoll) {
    resetPollClock(entry);
    return;
  }
  const now = Date.now();
  if (isDocumentHidden()) {
    pausePollClock(entry, now);
    return;
  }
  if (entry.pollSegmentStartedAt === null) {
    entry.pollSegmentStartedAt = now;
  }
  const elapsed = getPollElapsedMs(entry, now);
  if (elapsed >= GIVE_UP_MS) {
    giveUp(entry, now);
    if (notifyOnGiveUp) {
      notifyListeners(entry);
    }
    return;
  }
  const delay = elapsed < FAST_FOR_MS ? FAST_MS : SLOW_MS;
  entry.pollTimer = setTimeout(() => {
    entry.pollTimer = null;
    const tickNow = Date.now();
    if (isDocumentHidden()) {
      pausePollClock(entry, tickNow);
      return;
    }
    if (getPollElapsedMs(entry, tickNow) >= GIVE_UP_MS) {
      giveUp(entry, tickNow);
      notifyListeners(entry);
      return;
    }
    void analyticsStore.refresh(entry.scope);
  }, delay);
}

function handleVisibilityChange(): void {
  const now = Date.now();
  if (isDocumentHidden()) {
    for (const entry of cache.values()) {
      pausePollClock(entry, now);
      if (entry.pollTimer) {
        clearTimeout(entry.pollTimer);
        entry.pollTimer = null;
      }
    }
    return;
  }
  for (const entry of cache.values()) {
    const hasUnsettled = ANALYTICS_SECTION_NAMES.some(
      (name) => !isSettled(entry.state.sections[name])
    );
    const shouldPoll =
      entry.listeners.size > 0 && (entry.state.recomputing || hasUnsettled);
    if (!shouldPoll) continue;
    if (getPollElapsedMs(entry, now) >= GIVE_UP_MS) {
      giveUp(entry, now);
      notifyListeners(entry);
      continue;
    }
    if (entry.pollSegmentStartedAt === null) {
      entry.pollSegmentStartedAt = now;
    }
    void analyticsStore.refresh(entry.scope);
  }
}

if (typeof document !== "undefined") {
  document.addEventListener("visibilitychange", handleVisibilityChange);
}

export const analyticsStore = {
  refresh(scope: string): Promise<void> {
    const key = getEntryKey(scope);
    let entry = cache.get(key);
    if (!entry) {
      entry = createEntry(scope);
      cache.set(key, entry);
    }

    if (entry.inFlight) {
      return entry.inFlight;
    }

    const promise = (async () => {
      try {
        const res = await getAnalyticsScope(scope);
        entry.state = {
          sections: res.sections ?? {},
          recomputing: Boolean(res.recomputing),
          fetchError: null,
          loadedAt: Date.now(),
        };
        schedulePolling(entry, false);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : "Failed to load analytics data";
        entry.state = {
          ...entry.state,
          fetchError: message || "Failed to load analytics data",
        };
      } finally {
        entry.inFlight = null;
        notifyListeners(entry);
      }
    })();

    entry.inFlight = promise;
    return promise;
  },

  subscribe(scope: string, listener: () => void): () => void {
    const key = getEntryKey(scope);
    let entry = cache.get(key);
    if (!entry) {
      entry = createEntry(scope);
      cache.set(key, entry);
    }

    entry.listeners.add(listener);

    const isStale = entry.state.loadedAt === null || Date.now() - entry.state.loadedAt > FRESH_MS;
    if (isStale) {
      void this.refresh(scope);
    } else {
      schedulePolling(entry, true);
    }

    return () => {
      entry.listeners.delete(listener);
      if (entry.listeners.size === 0) {
        if (entry.pollTimer) {
          clearTimeout(entry.pollTimer);
          entry.pollTimer = null;
        }
        pausePollClock(entry, Date.now());
      }
    };
  },

  resetPolling(scope: string): void {
    const entry = cache.get(getEntryKey(scope));
    if (!entry) return;
    if (entry.pollTimer) {
      clearTimeout(entry.pollTimer);
      entry.pollTimer = null;
    }
    resetPollClock(entry);
  },

  getSnapshot(scope: string): StoreState {
    const key = getEntryKey(scope);
    return cache.get(key)?.state ?? EMPTY;
  },

  invalidate(scope?: string): void {
    if (scope !== undefined) {
      for (const [key, entry] of cache.entries()) {
        if (key.endsWith(`|${scope}`)) {
          if (entry.pollTimer) {
            clearTimeout(entry.pollTimer);
            entry.pollTimer = null;
          }
          entry.inFlight = null;
          entry.state = EMPTY;
          cache.delete(key);
          for (const listener of entry.listeners) {
            listener();
          }
        }
      }
    } else {
      for (const [, entry] of cache.entries()) {
        if (entry.pollTimer) {
          clearTimeout(entry.pollTimer);
          entry.pollTimer = null;
        }
        entry.inFlight = null;
        entry.state = EMPTY;
        for (const listener of entry.listeners) {
          listener();
        }
      }
      cache.clear();
    }
  },
};

const AGGREGATE_FIELD: Record<string, string> = {
  allocation: "allocation",
  stock_holdings: "stock_holdings",
  valuation: "valuation",
  overlap: "overlap",
  asset_allocation: "asset_allocation",
  cap_allocation: "cap_allocation",
  ter: "ter",
  ter_direct_regular: "ter",
  benchmark: "benchmark",
  benchmark_funds: "comparison",
  category_ranking: "ranking",
  ranking: "ranking",
  investment_withdrawal: "data",
  fund_manager: "fund_manager",
};

export function useMfAnalytics<S extends AnalyticsSectionName>(name: S): {
  status: "loading" | "ready" | "failed" | "error";
  data: SectionPayload<S> | null;
  retry: () => void;
  updating: boolean;
} {
  const { viewMode, memberId } = useScope();
  const scope = viewMode === "aggregate" ? "combined" : memberId ?? "";

  const snapshot = useSyncExternalStore(
    useCallback(
      onStoreChange => {
        if (!scope) return () => {};
        return analyticsStore.subscribe(scope, onStoreChange);
      },
      [scope]
    ),
    useCallback(() => {
      if (!scope) return EMPTY;
      return analyticsStore.getSnapshot(scope);
    }, [scope]),
    () => EMPTY
  );

  const section = snapshot.sections[name];

  let status: "loading" | "ready" | "failed" | "error" = "loading";
  let data: SectionPayload<S> | null = null;

  if (section && section.payload !== null) {
    status = "ready";
    if (viewMode === "aggregate") {
      const field = AGGREGATE_FIELD[name];
      const payloadObj = section.payload as Record<string, unknown>;
      data = (field && field in payloadObj ? payloadObj[field] : payloadObj) as SectionPayload<S>;
    } else {
      data = section.payload as SectionPayload<S>;
    }
  } else if (section && section.failed_at !== null) {
    status = "failed";
    data = null;
  } else if (snapshot.fetchError !== null) {
    status = "error";
    data = null;
  }

  const updating = name === "ranking" && data !== null && !isPerformanceRanking(data);
  if (updating) data = null;

  const retry = useCallback(() => {
    if (!scope) return;
    analyticsStore.resetPolling(scope);
    void Promise.resolve(retryAnalyticsScope(scope))
      .catch(() => {})
      .then(() => analyticsStore.refresh(scope));
  }, [scope]);

  return { status, data, retry, updating };
}
