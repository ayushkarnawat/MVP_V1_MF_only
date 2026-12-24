const RELOAD_STORAGE_KEY = "unifolio:preload-reload-at";
const RELOAD_COOLDOWN_MS = 60_000;

export function reloadOnce(reload: () => void = () => window.location.reload()): () => void {
  if (typeof window === "undefined") return () => {};

  const handlePreloadError = (event: Event) => {
    const now = Date.now();
    try {
      const previous = Number(window.sessionStorage.getItem(RELOAD_STORAGE_KEY) ?? "0");
      if (Number.isFinite(previous) && previous > 0 && now - previous < RELOAD_COOLDOWN_MS) {
        return;
      }
      window.sessionStorage.setItem(RELOAD_STORAGE_KEY, String(now));
    } catch {
      return;
    }
    event.preventDefault();
    reload();
  };

  window.addEventListener("vite:preloadError", handlePreloadError);
  return () => {
    window.removeEventListener("vite:preloadError", handlePreloadError);
  };
}
