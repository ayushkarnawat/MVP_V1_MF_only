import type { AdminMe } from "../../lib/adminTypes";
import type { EmailData } from "./emailApi";
export const emailMockup: EmailData = {
  tiles: [
    { key: "sent", label: "Sent (30 days)", value: "8,412", tone: "neutral", note: "codes, reminders, alerts" },
    { key: "bounced", label: "Bounced", value: "37", tone: "warn", note: "0.4%" },
    { key: "complaints", label: "Complaints", value: "1", tone: "neg", note: "marked as spam" },
    { key: "suppressed", label: "Suppressed", value: "52", tone: "neutral", note: "never emailed again" },
  ], rows: [
    { at: "2026-11-30T09:02:00+05:30", at_label: "Today 09:02", to_masked: "r•••@example.test", email_label: "Monthly reminder", came_back: "Bounced: mailbox full", action_label: "Account" },
    { at: "2026-11-29T09:02:00+05:30", at_label: "Yesterday", to_masked: "ops alert list", email_label: "Job failed: stock-fundamentals", came_back: "Delivered", action_label: "" },
    { at: "2026-11-28T09:02:00+05:30", at_label: "28 Nov", to_masked: "a•••@example.test", email_label: "Sign-in code", came_back: "Complaint", action_label: "Suppression" },
  ],
};
export const emailOwner: AdminMe = { id: "admin-alpha", name: "Alpha", email: "alpha@example.test", role: "owner", permissions: ["users.support", "refdata.edit"], environment: "staging", idle_seconds_left: 1440, session_seconds_left: 28000, features: { mfcentral: true } };
