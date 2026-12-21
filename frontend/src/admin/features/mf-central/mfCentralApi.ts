import { adminFetch } from "../../lib/adminApi";

/** What GET /admin/api/mf-central sends (backend services/admin/mfc_admin.py MfcPage). */
export interface WireMfcPage {
  used: number; limit: number; pct: string;
  by_day: Record<string, number>;
  by_member: Record<string, number>;
  policy: Record<string, unknown>;
}

export interface MfcData {
  used: number; limit: number; pct: string;
  by_day: { date: string; used: number }[];
  by_member: { member_id: string; member_label: string; used: number }[];
  policy: { member_pulls: number; member_period_days: number; family_pulls_per_month: number; reserve: number; year_start: string };
}

const num = (value: unknown) => (typeof value === "number" ? value : Number(value ?? 0));

// fix/admin-rc6: by_day and by_member arrive as objects keyed by date and member id (the page
// crashed on `by_day.map`), and the policy keys carry the full setting names ("mfc.quota.reserve").
// The backend sends no member names, so a member shows as the start of its id.
export function toMfcData(wire: WireMfcPage): MfcData {
  const policy = wire.policy ?? {};
  const pct = Number(wire.pct);
  return {
    used: wire.used,
    limit: wire.limit,
    pct: Number.isFinite(pct) ? String(Math.round(pct * 10) / 10) : String(wire.pct),
    by_day: Object.entries(wire.by_day ?? {}).sort(([a], [b]) => a.localeCompare(b)).map(([date, used]) => ({ date, used })),
    by_member: Object.entries(wire.by_member ?? {}).map(([member_id, used]) => ({ member_id, member_label: `Member ${member_id.slice(0, 8)}`, used })),
    policy: {
      member_pulls: num(policy["mfc.quota.member_pulls"]),
      member_period_days: num(policy["mfc.quota.member_period_days"]),
      family_pulls_per_month: num(policy["mfc.quota.family_pulls_per_month"]),
      reserve: num(policy["mfc.quota.reserve"]),
      year_start: String(policy["mfc.quota.year_start"] ?? "—"),
    },
  };
}

export async function fetchMfCentral(): Promise<MfcData> { return toMfcData(await adminFetch<WireMfcPage>("/mf-central")); }
