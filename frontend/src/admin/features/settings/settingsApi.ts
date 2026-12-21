import { adminFetch } from "../../lib/adminApi";
import type { HistoryRow, ScheduleSettingBody, SettingValue } from "../../lib/adminModulesTypes";
export interface SettingRow { key: string; used_by: string; value: SettingValue; value_text: string; since: string; next_change: string; min: string | null; max: string | null; kind?: string }

/** What GET /admin/api/settings sends (backend services/admin/settings_catalog.py SettingRow): one current version per key.
 * kind/min/max arrive from fix/admin-rc7 on; an older backend leaves them out, so they are optional here. */
export interface WireSettingRow { key: string; value: SettingValue; from_: string | null; by: string | null; reason: string | null; state: "now" | "scheduled" | "past" | "seed"; kind?: string | null; min?: string | null; max?: string | null }

// What input the drawer draws. The backend's kind wins; without it (older backend) the value's own type decides.
export function settingKind(row: { kind?: string | null; value: SettingValue }): string {
  if (row.kind) return row.kind;
  const value = row.value;
  if (typeof value === "boolean") return "bool";
  if (typeof value === "number") return "decimal";
  if (typeof value === "string" && /^-?\d+(\.\d+)?$/.test(value)) return "decimal";
  if (typeof value === "string" && /^\d{2}:\d{2}$/.test(value)) return "time";
  if (typeof value === "string") return "str";
  return "json";
}

export function settingValueText(value: SettingValue): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

// fix/admin-rc6: the page read used_by/value_text/since/next_change/min/max, none of which the backend
// sends; `since` was undefined and the date formatter threw on `.split`. The list has no "used by",
// range or next change, so those show a dash and the drawer's own history lists scheduled versions.
export function toSettingRow(wire: WireSettingRow): SettingRow {
  return { key: wire.key, used_by: "—", value: wire.value, value_text: settingValueText(wire.value),
    since: wire.from_ ?? "", next_change: "—", min: wire.min ?? null, max: wire.max ?? null, kind: settingKind(wire) };
}
export async function fetchSettings(): Promise<SettingRow[]> {
  const rows = await adminFetch<WireSettingRow[]>("/settings");
  return (Array.isArray(rows) ? rows : []).map(toSettingRow);
}
export function fetchSettingHistory(key: string): Promise<HistoryRow[]> { return adminFetch(`/settings/${encodeURIComponent(key)}/history`); }
export function scheduleSetting(key: string, body: ScheduleSettingBody): Promise<{ id: number }> { return adminFetch("/settings", { method: "POST", body: JSON.stringify({ key, ...body }) }); }
