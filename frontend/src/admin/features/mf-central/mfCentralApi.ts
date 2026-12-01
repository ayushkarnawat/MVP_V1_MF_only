import { adminFetch } from "../../lib/adminApi";
import type { MfcPage } from "../../lib/adminModulesTypes";
export interface MfcData extends MfcPage {
  by_day: { date: string; used: number }[];
  by_member: { member_id: string; member_label: string; used: number }[];
  policy: { member_pulls: number; member_period_days: number; family_pulls_per_month: number; reserve: number; year_start: string };
}
export function fetchMfCentral(): Promise<MfcData> { return adminFetch("/mf-central"); }
