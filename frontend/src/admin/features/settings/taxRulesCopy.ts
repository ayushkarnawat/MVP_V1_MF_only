export const taxRulesCopy = {
  title: "Rules & settings",
  subtitle: "Tax rules, tax year 2026-27. A version is drafted by Ops, approved by the CA, then becomes active on its date. An active version can't be edited.",
  caseSuite: "Case suite (PDF)", segments: ["App settings · 14", "Tax rules · 2 versions"],
  steps: ["Drafted · Ops, 28 Nov", "CA approval", "Active from 1 Apr 2026 (back-dated rules need the CA)"],
  comparisonTitle: "Version 2 (draft) vs version 1 (active)", waiting: "Waiting for CA",
  headers: ["Tax class", "Long-term after", "STCG", "LTCG", "Exemption", "Change"],
  taxNote: "Plus surcharge (max 15% on these gains) and 4% cess. Known-answer tests: ₹20,940 (07) and ₹27,420 (03) pass on this draft.",
  approvalTitle: "CA approval",
  approvalBody: "Signed in as a Reviewer (CA), the CA can read this version and the case suite, and record approval. Nobody else can approve, and the person who drafted it can't approve their own draft.",
  draftedBy: "Drafted by", drafterName: "N. R.", drafterRole: "Ops", reviewer: "Reviewer", reviewerName: "CA (to be named, Q14)", reviewerRole: "Reviewer (CA)", suiteLabel: "Case suite", caseSuiteResult: "38 cases · all pass",
  approve: "Approve (CA only)", sendBack: "Send back with a note",
  // NEW: adapter and approval-dialog states are not drawn (C7).
  NEW_notAvailable: "Tax rules are not available yet.", NEW_reason: "Reason", NEW_confirm: "Confirm", NEW_cancel: "Cancel",
  NEW_ownDraft: "The person who drafted this version cannot approve it.", NEW_saved: "Review recorded.", NEW_error: "Could not record this review. Try again.",
  // NEW: names for backend tax classes (same as the backend's labels in services/tax/rules_admin.py).
  NEW_classLabels: { equity_oriented: "Equity-oriented", specified: "Specified mutual fund", other_debt: "Other debt", hybrid: "Hybrid", fof: "Fund of funds", gold: "Gold ETF", international: "International", other: "Other", income: "Income" } as Record<string, string>,
  NEW_months: "months", NEW_none: "—",
} as const;
