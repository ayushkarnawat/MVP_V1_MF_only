import { adminFetch } from "../../lib/adminApi";
import type { HistoryRow, ScheduleSettingBody, SettingValue } from "../../lib/adminModulesTypes";
export interface SettingRow { key: string; used_by: string; value: SettingValue; value_text: string; since: string; next_change: string; min: string | null; max: string | null }
export function fetchSettings(): Promise<SettingRow[]> { return adminFetch("/settings"); }
export function fetchSettingHistory(key: string): Promise<HistoryRow[]> { return adminFetch(`/settings/${encodeURIComponent(key)}/history`); }
export function scheduleSetting(key: string, body: ScheduleSettingBody): Promise<{ id: number }> { return adminFetch("/settings", { method: "POST", body: JSON.stringify({ key, ...body }) }); }
