import { adminFetch } from "../../lib/adminApi";
import type { QualityTiles, QueueRow, ResolveBody } from "../../lib/adminModulesTypes";
export function fetchQuality(): Promise<QualityTiles> { return adminFetch("/quality"); }
export function fetchQueue(kind?: string, cursor?: string): Promise<QueueRow[]> {
  const query = new URLSearchParams();
  if (kind) query.set("kind", kind); if (cursor) query.set("cursor", cursor);
  return adminFetch(`/quality/queue${query.size ? `?${query}` : ""}`);
}
export function resolveDifference(id: string, body: ResolveBody): Promise<void> {
  return adminFetch(`/quality/${encodeURIComponent(id)}/resolve`, { method: "POST", body: JSON.stringify(body) });
}
