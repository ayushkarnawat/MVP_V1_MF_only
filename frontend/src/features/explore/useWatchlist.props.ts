import type { WatchlistRow } from "./types";
export interface UseWatchlistResult {
  status: "loading" | "ready" | "error" | "unavailable"; rows: WatchlistRow[];
  has: (schemeId: string) => boolean; add: (schemeId: string, alerts?: boolean) => Promise<void>;
  remove: (schemeId: string) => Promise<void>; setAlerts: (schemeId: string, alerts: boolean) => Promise<void>;
  error: string | null; retry: () => void;
}
