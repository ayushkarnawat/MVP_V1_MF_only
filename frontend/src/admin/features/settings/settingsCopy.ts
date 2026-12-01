export const settingsCopy = {
  title: "Rules & settings",
  subtitle: "Values the app reads at run time. Each value has an effective date; nothing is overwritten, a new version is added.",
  schedule: "Schedule a change", segments: ["App settings · 14", "Tax rules · 2 versions"],
  headers: ["Key", "Used by", "Value now", "Since", "Next change", ""], history: "History",
  smallHoldingDescription: "Funds below this share of the mutual fund value are listed in \"Funds under 2%\" on Overview.",
  now: "Now", seed: "Seed", created: "created", seedReason: "Seed with migration 0055",
  scheduleNew: "Schedule a new value", newValue: "New value", valueHint: "Allowed: 0.5 to 5.0",
  effectiveFrom: "Effective from", dateHint: "Today or later only", reason: "Reason for this change", required: "Required",
  reasonExample: "Lower the line after the January stakeholder review",
  reasonHint: "Saved in the audit log with your name, the time, and the value before and after.", submit: "Schedule change", cancel: "Cancel",
  // NEW: contract quota window replaces the obsolete cooldown-hours row (C10).
  NEW_mfcWindow: "MF Central refresh window (days)",
  // NEW: validation, result and unavailable strings have no drawing (C7).
  NEW_invalid: "Enter a value in range, a date today or later, and a reason.", NEW_saved: "Change scheduled.", NEW_error: "Could not schedule this change. Try again.",
} as const;
