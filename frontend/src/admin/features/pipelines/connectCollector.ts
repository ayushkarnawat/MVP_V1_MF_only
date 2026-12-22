export interface ConnectCollectorPayload {
  base: string;
  key: string;
  name: string;
}

interface ChromeRuntimeLike {
  lastError?: { message?: string };
  sendMessage?: (
    extensionId: string,
    message: unknown,
    callback: (response?: unknown) => void,
  ) => void;
}

export function connectCollector(
  extensionId: string,
  payload: ConnectCollectorPayload,
): Promise<"connected" | "not_installed"> {
  const runtime = (
    globalThis as { chrome?: { runtime?: ChromeRuntimeLike } }
  ).chrome?.runtime;

  if (!runtime || typeof runtime.sendMessage !== "function") {
    return Promise.resolve("not_installed");
  }

  return new Promise((resolve) => {
    try {
      runtime.sendMessage?.(extensionId, payload, (response?: unknown) => {
        if (
          runtime.lastError ||
          !response ||
          typeof response !== "object" ||
          !("ok" in response) ||
          !(response as { ok?: unknown }).ok
        ) {
          resolve("not_installed");
          return;
        }
        resolve("connected");
      });
    } catch {
      resolve("not_installed");
    }
  });
}
