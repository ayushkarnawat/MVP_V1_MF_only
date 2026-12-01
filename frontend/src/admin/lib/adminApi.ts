export class AdminAuthError extends Error {}
export class AdminPermissionError extends Error {}
export class AdminLockedError extends Error {
  readonly retryAfterSeconds: number;
  constructor(retryAfterSeconds: number) {
    super("Admin sign-in locked");
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

let onSignedOut: () => void = () => {};
export function setOnSignedOut(fn: () => void): void { onSignedOut = fn; }

export async function adminFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!path.startsWith("/") || path.startsWith("//") || /[\\#]|%2e|%2f|%5c/i.test(path) || path.split(/[/?]/).includes("..")) {
    throw new Error("Expected an admin API path");
  }
  const headers = new Headers(init.headers);
  headers.delete("Authorization");
  headers.set("Content-Type", "application/json");
  headers.set("Accept", "application/json");
  const response = await fetch(`/admin/api${path}`, { ...init, headers, credentials: "same-origin", cache: "no-store" });
  if (response.status === 401) {
    onSignedOut();
    throw new AdminAuthError("Admin session ended");
  }
  if (response.status === 403) throw new AdminPermissionError("Admin permission denied");
  if (response.status === 423 || response.status === 429) {
    const seconds = Number(response.headers.get("Retry-After") ?? "0");
    throw new AdminLockedError(Number.isFinite(seconds) && seconds >= 0 ? seconds : 0);
  }
  if (!response.ok) throw new Error(`Admin request failed (${response.status})`);
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
