export const referenceCopy = {
  debtClassesTitle: "Funds whose class changed since the last run",
  debtTabs: ["Overrides", "Classes changed", "Unknown headings"],
  debtHeaders: ["Fund", "AMFI heading", "Before", "Now", "Action"],
  debtOverrideNote: "An override is recorded with a reason and the approver; the CA reviews tax-class overrides.",
  title: "Reference data", subtitle: "Escalation directory. Rows are fetched from the official lists; a person checks each against its source before users see it.",
  refetch: "Re-fetch sources", addRow: "Add row", segments: ["Escalation", "Exit loads · 312", "Tax-class overrides · 14", "SEBI registers", "ARN cache"],
  escalationToVerify: (count: number) => (count > 0 ? `Escalation · ${count} to verify` : "Escalation"),
  headers: ["Kind", "Name", "Fetched value", "Source", "Status"],
  panelNote: "The monthly re-fetch found a different value from the one users see now.", oldLabel: "Users see now", fetchedLabel: "Fetched 30 Nov",
  openSource: "Open the source page ↗", sourceNote: "· AMFI AMC contact list, fetched 05:40",
  verify: "Verify and publish", keepOld: "Keep the old value", publishNote: "Nothing reaches the Contacts page until it is verified. Each row shows users \"checked on\" with this date.",
  // NEW: action dialogs and unavailable states are not drawn (C7).
  NEW_reason: "Reason", NEW_confirm: "Confirm", NEW_cancel: "Cancel", NEW_saved: "Reference review recorded.", NEW_error: "Could not record this reference review. Try again.", NEW_empty: "No rows in this view.",
} as const;
