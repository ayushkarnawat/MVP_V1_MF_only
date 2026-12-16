export const emailCopy = {
  title: "Email & messages", subtitle: "What we sent, what came back, and who we must not email again.",
  tileLabels: ["Sent (30 days)", "Bounced", "Complaints", "Suppressed"],
  tileNotes: ["codes, reminders, alerts", "0.4%", "marked as spam", "never emailed again"],
  headers: ["When", "To", "Email", "What came back"], account: "Account", suppression: "Suppression",
  // NEW: suppression and banner editing controls are undrawn.
  NEW_editBanner: "Edit site banner", NEW_bannerText: "Banner text", NEW_tone: "Tone", NEW_starts: "Starts at", NEW_ends: "Ends at",
  NEW_reason: "Reason", NEW_save: "Save banner", NEW_end: "End banner", NEW_cancel: "Cancel",
  NEW_suppressions: "Email suppressions", NEW_email: "Email", NEW_suppress: "Stop email to this address",
  NEW_sent: "Sent", NEW_cameBack: "Bounced or complaint",
  sentOnly: "Sent only",
} as const;
