export interface ConnectCollectorPayload {
  base: string;
  id: string;
  key: string;
  name: string;
}

export const COLLECTOR_ID = "dfdemhcacobmhonmobdhhbjageibgfkd";

interface ChromeRuntimeLike {
  lastError?: { message?: string };
  sendMessage?: (
    extensionId: string,
    message: unknown,
    callback: (response?: unknown) => void,
  ) => void;
}

function message(extensionId: string, payload: unknown): Promise<unknown> {
  const runtime = (
    globalThis as { chrome?: { runtime?: ChromeRuntimeLike } }
  ).chrome?.runtime;

  if (!runtime || typeof runtime.sendMessage !== "function") {
    return Promise.resolve(null);
  }

  return new Promise((resolve) => {
    // A missing extension answers at once; an installed one may first have to be woken by Chrome.
    const timer = setTimeout(() => resolve(null), 5000);
    try {
      runtime.sendMessage?.(extensionId, payload, (response?: unknown) => {
        clearTimeout(timer);
        resolve(runtime.lastError ? null : response);
      });
    } catch {
      clearTimeout(timer);
      resolve(null);
    }
  });
}

function confirmed(response: unknown): response is { ok: true; id?: unknown } {
  return typeof response === "object" && response !== null && "ok" in response && response.ok === true;
}

export async function collectorStatus(id: string): Promise<{ installed: boolean; deviceId: string | null }> {
  const response = await message(id, { ask: "status", base: location.origin });
  if (!confirmed(response)) return { installed: false, deviceId: null };
  return { installed: true, deviceId: typeof response.id === "string" ? response.id : null };
}

export async function connectCollector(extensionId: string, payload: ConnectCollectorPayload): Promise<"connected" | "not_installed"> {
  return confirmed(await message(extensionId, payload)) ? "connected" : "not_installed";
}
