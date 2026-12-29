import { vaultConsentCopy } from "@/lib/vaultConsentCopy";

export const contentCopy = {
  title: "Content", subtitle: "Words and media the app shows that must be versioned: consent texts, tutorial videos, email templates.",
  newConsent: "New consent version", segments: ["Consent texts", "Tutorial videos · 4", "Email templates · 6", "Mira explainers"],
  headers: ["Consent", "Version", "Effective", "Accepted by"], selectedTitle: "Vault: storing documents · v1 draft", draft: "Draft",
  vaultText: `**${vaultConsentCopy.consentHeading}**\n\n${vaultConsentCopy.consentPoints.map(point => `- ${point}`).join("\n")}`,
  vaultForwardingText: `**Receive documents by email**

- Unifolio gives you a private forwarding address. Documents attached to emails sent there from recognised senders are filed in your Vault. If we cannot tell whose a document is, we hold it for up to 24 hours for you to choose, then remove it.
- Unifolio reads only what is sent to that address; it does not connect to your mailbox.
- Activity shows what arrived and what happened to it.
- A forwarded CAS is held for up to 24 hours so you can import it, then removed. The clean-up can take about an hour longer.
- You can turn forwarding off at any time.`,
  effectiveFrom: "Effective from", onRelease: "On release", whoMustAccept: "Who must accept", firstUse: "First use of the Vault",
  publishNote: "Publishing a new version makes users accept it again the next time they use the feature. Old versions stay readable, with who accepted them and when.",
  publish: "Publish (needs legal OK)", preview: "Preview as a user",
  // NEW: draft/approval/test-send reason dialogs are undrawn. Connect-email is deferred (Q50).
  NEW_reason: "Reason", NEW_confirm: "Confirm", NEW_cancel: "Cancel", NEW_testSend: "Send a test to me", NEW_approve: "Record approval",
  NEW_notPublishable: "This version is already published or retired, so it cannot be published again.",
  NEW_published: "Published",
  // NEW (fix/admin-rc7): how to publish a consent text, and the missing-Vault-draft state; supplied for owner review.
  NEW_helpTitle: "Publishing a consent text, for example the Vault consent",
  NEW_helpSteps: [
    "In Consent texts, pick the row, for example “Vault: storing documents”. Its wording shows on the right.",
    "When legal has OK'd that wording, press “Record approval” and give the reason (for example who gave the legal OK).",
    "Then press “Publish (needs legal OK)”. Users are asked to accept the new version the next time they use the feature.",
  ],
  NEW_helpOwnerOnly: "Only an Owner can record approval and publish.",
  NEW_vaultMissing: "The Vault consent drafts are not in the list yet.",
  NEW_seed: "Create the Vault consent drafts",
  NEW_seedFailed: "Could not create them. Reload the page and try again.",
} as const;
