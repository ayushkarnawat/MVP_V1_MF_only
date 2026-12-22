import type { Store } from "./downloads";
export async function connect(message: unknown, sender: { origin?: string }, base: string, local: Store): Promise<{ ok: boolean; id?: string | null }> {
  if (sender.origin !== base || !message || typeof message !== "object") return { ok: false };
  const value = message as Record<string, unknown>;
  if (value.base !== base) return { ok: false };
  if (value.ask === "status") {
    try {
      const { connection } = await local.get("connection");
      const stored = connection as { base?: unknown; id?: unknown } | undefined;
      return { ok: true, id: stored?.base === base && typeof stored.id === "string" ? stored.id : null };
    } catch { return { ok: false }; }
  }
  if (typeof value.id !== "string" || !value.id || typeof value.key !== "string" || !value.key || typeof value.name !== "string") return { ok: false };
  try { await local.set({ connection: { base, id: value.id, key: value.key, name: value.name } }); return { ok: true }; }
  catch { return { ok: false }; }
}
