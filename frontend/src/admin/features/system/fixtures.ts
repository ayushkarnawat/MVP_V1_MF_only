import type { SystemData } from "./systemApi";
export const systemMockup: SystemData = {
  tiles: [
    { key: "backup", label: "Latest backup", value: "Today 01:06", note: "412 MB · alert past 26 hours", tone: "neutral" },
    { key: "disk", label: "Disk", value: "61%", note: "alert at 80%", tone: "neutral" },
    { key: "memory", label: "Memory at 06:00 peak", value: "72%", note: "worker 3 of 3 busy", tone: "neutral" },
    { key: "deployed", label: "Deployed", value: "m4-rc · 355cc8a1", note: "database migration 0054", tone: "neutral" },
    { key: "secrets", label: "Required secrets", value: "12 of 13 set", note: "SES_FEEDBACK_TOPIC missing (example)", tone: "neg" },
    { key: "cron", label: "Cron vs registry", value: "Matches", note: "checked 09:00", tone: "neutral" },
  ], secrets: { set_count: 12, total: 13, missing: ["SES_FEEDBACK_TOPIC"] }, backup: { at: "2026-11-30T01:06:00+05:30", alert: false },
};
export const systemBackupLate: SystemData = { ...systemMockup, backup: { at: "2026-11-29T07:11:00+05:30", alert: true }, tiles: systemMockup.tiles.map(tile => tile.key === "backup" ? { ...tile, value: "Yesterday 07:11", tone: "neg", note: "Latest backup is more than 26 hours old." } : tile) };
