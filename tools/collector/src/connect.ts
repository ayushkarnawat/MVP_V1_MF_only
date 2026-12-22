import type { Store } from "./downloads";
export async function connect(message: unknown, sender: { origin?: string }, base: string, local: Store): Promise<{ ok: boolean }> {
  if (sender.origin !== base || !message || typeof message !== "object") return { ok: false };
  const value = message as Record<string, unknown>;
  if (value.base !== base || typeof value.key !== "string" || !value.key || typeof value.name !== "string") return { ok: false };
  try { await local.set({ connection: { base, key: value.key, name: value.name } }); return { ok: true }; }
  catch { return { ok: false }; }
}
