export const systemCopy = {
  title: "System", subtitle: "Read-only. Deploys, restores and server fixes stay on the SSH runbooks.",
  tileLabels: ["Latest backup", "Disk", "Memory at 06:00 peak", "Deployed", "Required secrets", "Cron vs registry"],
  tileNotes: ["412 MB · alert past 26 hours", "alert at 80%", "worker 3 of 3 busy", "database migration 0054", "SES_FEEDBACK_TOPIC missing (example)", "checked 09:00"],
  // NEW: late-backup state has no drawing.
  NEW_backupLate: "Latest backup is more than 26 hours old.",
} as const;
