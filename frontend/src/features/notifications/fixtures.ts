import type { NotificationItem, PreferencesResponse, ReminderSettingsResponse } from "./types";

// Fictitious people and messages transcribed from NT 1–3. Freeze the clock at
// 1 Dec 2026, 12:00 IST for the four mockup time labels.
export const fxNow = new Date("2026-12-01T12:00:00+05:30");
export const fxBellFour: NotificationItem[] = [
  {
    id: "nt-no-statement", kind: "no_statement_member",
    title: "Asha has no statement yet", body: "Add one to see her funds in your totals.",
    link: "/profile/family", read_at: null, created_at: "2026-12-01T10:00:00+05:30",
  },
  {
    id: "nt-locked-pdf", kind: "import_needs_you",
    title: "A locked PDF arrived in your Vault", body: "Enter its password to file it.",
    link: "/portfolio/mutual-funds/vault", read_at: null, created_at: "2026-11-30T10:00:00+05:30",
  },
  {
    id: "nt-report", kind: "report_ready",
    title: "Your tax report for 2026-27 is ready", body: "Downloaded, and kept in Vault › Reports.",
    link: "/portfolio/mutual-funds/vault", read_at: "2026-11-28T11:00:00+05:30", created_at: "2026-11-28T10:00:00+05:30",
  },
  {
    id: "nt-journal", kind: "journal_review_due",
    title: 'Review date: "Alpha manager change"', body: "Your note from 2 Oct comes back with what changed since.",
    link: "/portfolio/mutual-funds/journal", read_at: "2026-11-26T11:00:00+05:30", created_at: "2026-11-26T10:00:00+05:30",
  },
];

export const fxPageFive: NotificationItem[] = [
  ...fxBellFour.map(item => ({ ...item })),
  {
    id: "nt-fetch", kind: "statement_imported",
    title: "Priya's MF Central fetch finished", body: "7 folios, 4 new transactions.",
    link: "/portfolio/mutual-funds/holdings", read_at: "2026-11-25T11:00:00+05:30", created_at: "2026-11-25T10:00:00+05:30",
  },
];

export const fxSettings: PreferencesResponse = {
  kinds: [
    { kind: "monthly_reminder", in_app: true, email: true, can_turn_off: true, required: false },
    { kind: "no_statement_member", in_app: true, email: true, can_turn_off: true, required: false },
    { kind: "journal_review_due", in_app: true, email: true, can_turn_off: true, required: false },
    { kind: "report_ready", in_app: true, email: true, can_turn_off: true, required: false },
    { kind: "registrar_request_update", in_app: true, email: true, can_turn_off: true, required: false },
    { kind: "folio_health_change", in_app: true, email: true, can_turn_off: true, required: false },
    { kind: "tax_lot_turning_long_term", in_app: true, email: false, can_turn_off: true, required: false },
    { kind: "xray_changes", in_app: true, email: false, can_turn_off: true, required: false },
    { kind: "security_account", in_app: false, email: true, can_turn_off: false, required: true },
  ],
  snooze_until: null,
};

export const fxReminderMembers: ReminderSettingsResponse = {
  head_name: "Rahul", email_masked: "r***@example.test", email_verified: true,
  members: [
    { member_id: "11111111-1111-4111-8111-111111111111", name: "Rahul", last_source: "mfcentral", last_date: "2026-11-30", on: true },
    { member_id: "22222222-2222-4222-8222-222222222222", name: "Priya", last_source: "cas", last_date: "2026-10-24", on: true },
    { member_id: "33333333-3333-4333-8333-333333333333", name: "Asha", last_source: null, last_date: null, on: true },
  ],
};
export const fxEmpty: NotificationItem[] = [];
export const fxError = new Error("Notifications could not be loaded.");
