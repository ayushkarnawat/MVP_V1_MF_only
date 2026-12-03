export const sourcesCopy = {
  title: "Source checks", subtitle: "Every outside address the code uses (84). Asked daily at 05:15 without following redirects; fund-house sites weekly on Sunday.",
  checkNow: "Check now", addSource: "Add source", segments: ["Changed · 2", "All · 84", "User-facing · 6", "Resolved this month · 3"],
  headers: ["Source", "Expected", "Seen today", "Used by", "First seen", "Emailed", ""],
  updateAddress: "Update address", acknowledge: "Mark as known",
  userFacingTitle: "While a user-facing page is down",
  userFacingBody: `The Vault's KFintech card shows "KFintech's page isn't answering. Upload a statement instead" until this is resolved. Nothing to switch by hand.`,
  emailsTitle: "Emails", emailsBody: "A change is emailed once when first seen, listed in the Monday reminder while it lasts, and emailed once more when it is resolved. Updating the address here resolves it.",
  // NEW: reason dialogs and results are undrawn (C7).
  NEW_reason: "Reason", NEW_confirm: "Confirm", NEW_cancel: "Cancel", NEW_ackTitle: "Mark this source as known",
  NEW_checkTitle: "Queue a source check", NEW_queued: "Source check queued.", NEW_known: "Source marked as known.",
} as const;
