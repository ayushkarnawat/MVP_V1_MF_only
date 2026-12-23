export class AdminAuthError extends Error {}
export class AdminPermissionError extends Error {
  readonly detail?: string;
  constructor(message = "Admin permission denied", detail?: string) {
    super(message);
    this.detail = detail;
  }
}
export class AdminLockedError extends Error {
  readonly retryAfterSeconds: number;
  constructor(retryAfterSeconds: number) {
    super("Admin sign-in locked");
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

// Same message as before (callers compare it), plus the status and server detail so a
// page can show readable text for a known refusal.
export class AdminRequestError extends Error {
  readonly status: number;
  readonly detail?: string;
  constructor(status: number, detail?: string) {
    super(`Admin request failed (${status})`);
    this.status = status;
    this.detail = detail;
  }
}

let onSignedOut: () => void = () => {};
export function setOnSignedOut(fn: () => void): void { onSignedOut = fn; }
/** For a caller with its own requests (file uploads): the server answered that the session has ended. */
export function signalSignedOut(): void { onSignedOut(); }

async function readDetail(response: Response): Promise<string | undefined> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    return typeof body?.detail === "string" && body.detail.trim() ? body.detail : undefined;
  } catch {
    return undefined;
  }
}

export async function adminFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!path.startsWith("/") || path.startsWith("//") || /[\\#]|%2e|%2f|%5c/i.test(path) || path.split(/[/?]/).includes("..")) {
    throw new Error("Expected an admin API path");
  }
  const headers = new Headers(init.headers);
  headers.delete("Authorization");
  headers.set("Content-Type", "application/json");
  headers.set("Accept", "application/json");
  // A call that never answers used to leave the page blank for ever; give up after 20 seconds.
  const signal = init.signal ?? (typeof AbortSignal.timeout === "function" ? AbortSignal.timeout(20_000) : undefined);
  const response = await fetch(`/admin/api${path}`, { ...init, headers, credentials: "same-origin", cache: "no-store", signal });
  if (response.status === 401) {
    onSignedOut();
    throw new AdminAuthError("Admin session ended");
  }
  if (response.status === 403) {
    const detail = await readDetail(response);
    throw new AdminPermissionError("Admin permission denied", detail);
  }
  if (response.status === 423 || response.status === 429) {
    const seconds = Number(response.headers.get("Retry-After") ?? "0");
    throw new AdminLockedError(Number.isFinite(seconds) && seconds >= 0 ? seconds : 0);
  }
  if (!response.ok) throw new AdminRequestError(response.status, await readDetail(response));
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
