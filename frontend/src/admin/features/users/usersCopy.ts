export const usersCopy = {
  title: "Users & support", subtitle: "Look up an account to help someone. Account details only: no portfolio values, holdings or statements.",
  searchHint: "Search by email, the last 4 digits of a phone, or an account ID. PAN is never searchable.",
  accountLabels: ["Signed up", "Family members", "Last import", "Last sign-in", "Vault", "Consent records"],
  actions: ["Resend sign-in code", "Unlock sign-in", "Process deletion request"],
  recentProblems: "Recent import problems", problemHeaders: ["When", "Member", "What happened"],
  breakglassExplanation: "To see holdings or values (for example, to check a wrong number the user reported), use Break-glass access. It asks for a reason and the ticket, lasts 30 minutes, and the user can be shown it later.",
  breakglassOpen: "Break-glass access…", breakglassTitle: "Break-glass access",
  portfolioWarning: (email: string) => `You are about to see ${email}'s portfolio: holdings, values and transactions, read-only. Statements and the vault stay closed.`,
  ticket: "Support ticket", reason: "Reason for this change", required: "Required",
  reasonHint: "Saved in the audit log with your name, the time, and the value before and after.",
  accessLasts: "Access lasts", duration30: "30 min", duration120: "2 hours",
  accessWarning: "Logged with your name, the reason and every page you open. Owners get an email. A Support role can't extend it.",
  openReadOnly: "Open read-only view", cancel: "Cancel",
  // NEW: approval, notes, countdown and action dialogs are undrawn.
  NEW_confirm: "Confirm", NEW_waitingOwner: "Waiting for an Owner's approval.", NEW_addNote: "Add note", NEW_notes: "Support notes",
  NEW_restore: "Restore during grace", NEW_reissue: "Reissue undo link", NEW_expired: "Read-only access has ended.",
  NEW_note: "Note", NEW_searchBlocked: "PAN is never searchable.", NEW_error: "Could not complete this action. Try again.",
} as const;
