import type { AdminMe } from "../../lib/adminTypes";
import type { MfcData } from "./mfCentralApi";
export const mfcOn: MfcData = {
  used: 3184, limit: 12000, pct: "26.53",
  by_day: [{ date: "2026-11-29", used: 12 }, { date: "2026-11-30", used: 18 }],
  by_member: [{ member_id: "rahul", member_label: "Rahul", used: 1 }, { member_id: "priya", member_label: "Priya", used: 2 }, { member_id: "asha", member_label: "Asha", used: 0 }],
  policy: { member_pulls: 2, member_period_days: 30, family_pulls_per_month: 6, reserve: 500, year_start: "01-01" },
};
export const mfcOff: null = null;
export const mfcOwner: AdminMe = { id: "owner-alpha", name: "Alpha", email: "alpha@example.test", role: "owner", permissions: ["settings.draft"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
