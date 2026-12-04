import { adminFetch } from "../../lib/adminApi";
import type { ReferenceTab } from "../../lib/adminModulesTypes";
import type { ClassChangedRow, ClassOverrideRow } from "./debtTypes";

export function fetchClassesChanged(since?: string): Promise<ClassChangedRow[]> {
  const query = since ? `?${new URLSearchParams({ since })}` : "";
  return adminFetch<ClassChangedRow[]>(`/reference/classes_changed${query}`);
}

export function fetchClassOverrides(): Promise<ClassOverrideRow[]> {
  return adminFetch<ClassOverrideRow[]>("/reference/class_overrides");
}
export interface ReferenceEntry { id: string; kind: string; name: string; fetched_value: string; source_label: string; source_url: string; status: string }
export interface ReferenceData { tab: ReferenceTab; rows: ReferenceEntry[]; selected_id: string; current_email: string; fetched_email: string; phone: string }
export function fetchReference(tab: ReferenceTab): Promise<ReferenceData> { return adminFetch(`/reference/${tab}`); }
export function verifyReference(id: string, reason: string): Promise<void> { return adminFetch(`/reference/escalation/${encodeURIComponent(id)}/verify`, { method: "POST", body: JSON.stringify({ reason }) }); }
export function keepOldReference(id: string, reason: string): Promise<void> { return adminFetch(`/reference/escalation/${encodeURIComponent(id)}/keep-old`, { method: "POST", body: JSON.stringify({ reason }) }); }
