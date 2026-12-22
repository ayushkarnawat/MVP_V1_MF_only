import { adminFetch } from "../../lib/adminApi";
import type { CollectorDevice, Intake } from "./panel/types";

export function history(period: string): Promise<Intake[]> {
  return adminFetch(`/pipelines/intakes?period=${encodeURIComponent(period)}`);
}
export function remove(id: number, reason: string): Promise<Intake> {
  return adminFetch(`/pipelines/intakes/${id}/remove`, { method: "POST", body: JSON.stringify({ reason }) });
}
export function devices(): Promise<CollectorDevice[]> { return adminFetch("/pipelines/collectors"); }
export function connect(name: string): Promise<{ device: CollectorDevice; key: string }> {
  return adminFetch("/pipelines/collectors", { method: "POST", body: JSON.stringify({ name }) });
}
export function revoke(id: string): Promise<void> {
  return adminFetch(`/pipelines/collectors/${encodeURIComponent(id)}`, { method: "DELETE" });
}
