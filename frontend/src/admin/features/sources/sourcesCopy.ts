export const sourcesCopy = {
  title: "Source checks", subtitle: "Every outside address the code uses. Asked daily at 05:15 without following redirects; fund-house sites weekly on Sunday.",
  // fix/admin-rc6: the counts were drawn into the mockup ("Changed · 2", "All · 84"); they now come from the
  // live list. The backend has no "resolved this month" history, so the fourth tab lists sources marked as known.
  subtitleCount: (count: number) => `Every outside address the code uses (${count}). Asked daily at 05:15 without following redirects; fund-house sites weekly on Sunday.`,
  checkNow: "Check now", addSource: "Add source", segmentNames: ["Changed", "All", "User-facing", "Marked as known"],
  segments: (counts: readonly number[]) => ["Changed", "All", "User-facing", "Marked as known"].map((name, i) => `${name} · ${counts[i] ?? 0}`),
  headers: ["Source", "Expected", "Seen today", "Used by", "First seen", "Emailed", ""],
  updateAddress: "Update address", acknowledge: "Mark as known",
  userFacingTitle: "While a user-facing page is down",
  userFacingBody: `The Vault's KFintech card shows "KFintech's page isn't answering. Upload a statement instead" until this is resolved. Nothing to switch by hand.`,
  emailsTitle: "Emails", emailsBody: "A change is emailed once when first seen, listed in the Monday reminder while it lasts, and emailed once more when it is resolved. Updating the address here resolves it.",
  // NEW: reason dialogs and results are undrawn (C7).
  NEW_reason: "Reason", NEW_confirm: "Confirm", NEW_cancel: "Cancel", NEW_ackTitle: "Mark this source as known",
  NEW_checkTitle: "Queue a source check", NEW_queued: "Source check queued.", NEW_known: "Source marked as known.",
  NEW_loadError: "The source list could not be loaded. Refresh the page to try again.",
} as const;
