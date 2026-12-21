import { useCallback, useEffect, useRef, useState } from "react";
import { assetGet } from "./api";
import type { AssetConsent, AssetResource, AssetResourceOptions, DataSource } from "./types";

export { useFundPageScope as useAssetScope } from "../individual-fund/useFundSection";
export type { AssetResource } from "./types";

export function useAssetResource<T>(path: string | null, options: AssetResourceOptions<T> = {}): AssetResource<T> {
  const optionsRef = useRef(options);
  optionsRef.current = options;
  const [attempt, setAttempt] = useState(0);
  const key = JSON.stringify([path, attempt]);
  const [state, setState] = useState<{ key: string; status: AssetResource<T>["status"]; data: T | null; error: unknown }>({
    key, status: path === null ? "empty" : "loading", data: null, error: null,
  });
  if (state.key !== key) {
    setState({ key, status: path === null ? "empty" : "loading", data: null, error: null });
  }
  const retry = useCallback(() => setAttempt(value => value + 1), []);

  useEffect(() => {
    if (path === null) return;
    const controller = new AbortController();
    void assetGet<T>(path, {
      signal: controller.signal,
      ...(attempt > 0 || path === "/assets/consent" ? { cache: "no-store" as const } : {}),
    }).then(data => {
      if (controller.signal.aborted) return;
      const unavailable = data !== null && typeof data === "object" && "status" in data && data.status === "unavailable";
      const status = unavailable || (data !== null && optionsRef.current.isUnavailable?.(data))
        ? "unavailable"
        : data === null || optionsRef.current.isEmpty?.(data) ? "empty" : "ready";
      setState({ key, status, data, error: null });
    }).catch((error: unknown) => {
      if (controller.signal.aborted) return;
      setState({ key, status: "error", data: null, error });
    });
    return () => controller.abort();
  }, [path, attempt, key]);

  if (path === null) return { status: "empty", data: null, error: null, retry };
  if (state.key !== key) return { status: "loading", data: null, error: null, retry };
  return { status: state.status, data: state.data, error: state.error, retry };
}

export function useAssetConsent(): AssetResource<AssetConsent> {
  return useAssetResource("/assets/consent");
}
export function useDataSources(): AssetResource<DataSource[]> {
  return useAssetResource("/assets/data-sources", { isEmpty: data => data.length === 0 });
}
