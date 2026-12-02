export const contentCopy = {
  title: "Content", subtitle: "Words and media the app shows that must be versioned: consent texts, tutorial videos, email templates.",
  newConsent: "New consent version", segments: ["Consent texts", "Tutorial videos · 4", "Email templates · 6"],
  headers: ["Consent", "Version", "Effective", "Accepted by"], selectedTitle: "Vault: storing documents · v1 draft", draft: "Draft",
  vaultText: "We keep the statements and documents you add to your Vault, encrypted, until you delete them or close your account. We use them only to show them to you and to file them by fund and member. CAS files are never kept here: they follow the 30-day rule. You can download or delete any document at any time.",
  effectiveFrom: "Effective from", onRelease: "On release", whoMustAccept: "Who must accept", firstUse: "First use of the Vault",
  publishNote: "Publishing a new version makes users accept it again the next time they use the feature. Old versions stay readable, with who accepted them and when.",
  publish: "Publish (needs legal OK)", preview: "Preview as a user",
  // NEW: draft/approval/test-send reason dialogs are undrawn. Connect-email is deferred (Q50).
  NEW_reason: "Reason", NEW_confirm: "Confirm", NEW_cancel: "Cancel", NEW_testSend: "Send a test to me", NEW_approve: "Record approval",
} as const;
