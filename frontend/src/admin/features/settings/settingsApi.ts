import { adminFetch } from "../../lib/adminApi";
import type { HistoryRow, ScheduleSettingBody, SettingValue } from "../../lib/adminModulesTypes";
export interface SettingRow { key: string; used_by: string; value: SettingValue; value_text: string; since: string; next_change: string; min: string | null; max: string | null }

/** What GET /admin/api/settings sends (backend services/admin/settings_catalog.py SettingRow): one current version per key. */
export interface WireSettingRow { key: string; value: SettingValue; from_: string | null; by: string | null; reason: string | null; state: "now" | "scheduled" | "past" | "seed" }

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
    since: wire.from_ ?? "", next_change: "—", min: null, max: null };
}
export async function fetchSettings(): Promise<SettingRow[]> {
  const rows = await adminFetch<WireSettingRow[]>("/settings");
  return (Array.isArray(rows) ? rows : []).map(toSettingRow);
}
export function fetchSettingHistory(key: string): Promise<HistoryRow[]> { return adminFetch(`/settings/${encodeURIComponent(key)}/history`); }
export function scheduleSetting(key: string, body: ScheduleSettingBody): Promise<{ id: number }> { return adminFetch("/settings", { method: "POST", body: JSON.stringify({ key, ...body }) }); }
