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
  // NEW (fix/admin-rc7): per-row change button, switch values, Owner approval and load states; supplied for owner review.
  NEW_change: "Change", NEW_propose: "Propose change", NEW_on: "On", NEW_off: "Off",
  NEW_jsonHint: "Written as JSON, the same shape as the value now.",
  NEW_ownerNote: "You are an Owner: your change is approved at once and takes effect on the date you choose.",
  NEW_pageNoteOwner: "Use Change on any row to set a new value. As an Owner your change is approved at once; History shows every earlier value.",
  NEW_pageNoteOther: "Use Propose change on any row. An Owner approves it before it takes effect; History shows every earlier value.",
  NEW_pageNoteReadOnly: "Read-only for your role. History shows every value and who set it.",
  NEW_savedOwner: (key: string, when: string) => `Change saved and approved: ${key} takes the new value from ${when}.`,
  NEW_savedProposal: (key: string) => `Change saved as a proposal for ${key}. An Owner must approve it before it takes effect.`,
  NEW_loading: "Loading settings…", NEW_loadError: "Settings could not be loaded. Reload the page to try again.",
  NEW_segmentSettings: (count: number) => `App settings · ${count}`,
} as const;
