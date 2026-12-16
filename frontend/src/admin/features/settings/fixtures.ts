import type { AdminMe } from "../../lib/adminTypes";
import type { HistoryRow } from "../../lib/adminModulesTypes";
import type { SettingRow } from "./settingsApi";
import { settingsCopy } from "./settingsCopy";
export const settingsMockup: SettingRow[] = [
  { key: "freshness.amber_days", used_by: "04 reminder, Home chip", value: "30", value_text: "30", since: "2026-12-01", next_change: "—", min: "1", max: null },
  { key: "freshness.red_days", used_by: "04 reminder, Home chip", value: "35", value_text: "35", since: "2026-12-01", next_change: "—", min: "1", max: null },
  { key: "reminders.day_of_month", used_by: "monthly-reminder-email", value: "10", value_text: "10", since: "2026-12-01", next_change: "—", min: "1", max: "28" },
  { key: "overview.small_holding_pct", used_by: "01 Funds under 2%", value: "2.0", value_text: "2.0", since: "2026-12-01", next_change: "—", min: "0.5", max: "5.0" },
  { key: "xray.change_pct", used_by: "08 X-Ray", value: "0.25", value_text: "0.25", since: "2026-12-01", next_change: "0.20 from 1 Jan", min: "0", max: null },
  { key: "mfc.quota.member_period_days", used_by: settingsCopy.NEW_mfcWindow, value: "30", value_text: "30", since: "2026-12-01", next_change: "—", min: "1", max: null },
];
export const settingsHistory: HistoryRow[] = [
  { value: "2.0", from_: "2026-12-01", by: "Ayush K.", reason: "Stakeholder ask, 27 Nov review", state: "now" },
  { value: "2.0", from_: null, by: "—", reason: "Seed with migration 0055", state: "seed" },
];
export const settingsOwner: AdminMe = { id: "owner-alpha", name: "Alpha", email: "alpha@example.test", role: "owner", permissions: ["settings.draft", "settings.approve", "taxrules.draft", "taxrules.activate"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
export const settingsOps: AdminMe = { ...settingsOwner, id: "ops-alpha", role: "ops", permissions: ["settings.draft", "taxrules.draft"] };
export const settingsSupport: AdminMe = { ...settingsOwner, id: "support-alpha", role: "support", permissions: [] };
export const settingsReviewer: AdminMe = { ...settingsOwner, id: "reviewer-beacon", name: "Beacon", email: "beacon@example.test", role: "reviewer", permissions: ["taxrules.approve", "refdata.taxclass"] };
