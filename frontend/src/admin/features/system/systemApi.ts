import { adminFetch } from "../../lib/adminApi";
import type { TodayTile } from "../../lib/adminTypes";
import { formatStamp } from "../../lib/istTime";

/** What GET /admin/api/system sends (backend services/admin/system.py SystemSnapshot). No tiles. */
export interface WireSystemSnapshot {
  backup: { at: string | null; status: string | null; bytes: number | null; alert: boolean };
  disk: { pct: number | null; alert: boolean };
  memory: { pct: number | null; alert: boolean };
  version: string | null;
  migration: string | null;
  secrets: { set_count: number; total: number; missing: string[] };
  cron: { matches: boolean; missing: string[]; differs: string[]; extra: string[]; checked_at: string | null; stale: boolean };
  host_at: string | null;
}

export interface SystemData { tiles: TodayTile[]; secrets: { set_count: number; total: number; missing: string[] }; backup: { at: string; alert: boolean } }

const tone = (alert: boolean): TodayTile["tone"] => (alert ? "neg" : "neutral");

// fix/admin-rc6: the page read `tiles`, which the backend never sends, and crashed on `tiles.map`.
// The tiles are now built here from the snapshot the backend does send.
export function toSystemData(wire: WireSystemSnapshot): SystemData {
  const mb = wire.backup.bytes !== null ? `${Math.round(wire.backup.bytes / 1_000_000)} MB · ` : "";
  const pct = (value: number | null) => (value === null ? "—" : `${value}%`);
  const missing = wire.secrets.missing;
  const cronValue = wire.cron.checked_at === null ? "Not checked" : wire.cron.matches ? "Matches" : "Differs";
  const cronDiffs = [...wire.cron.missing, ...wire.cron.differs, ...wire.cron.extra];
  const cronNote = wire.cron.checked_at === null
    ? "no crontab snapshot read yet"
    : `checked ${formatStamp(wire.cron.checked_at)}${cronDiffs.length ? ` · ${cronDiffs.join(", ")}` : ""}`;
  const tiles: TodayTile[] = [
    { key: "backup", label: "Latest backup", value: wire.backup.at ? formatStamp(wire.backup.at) : "None recorded",
      note: `${mb}alert past 26 hours`, tone: tone(wire.backup.alert) },
    { key: "disk", label: "Disk", value: pct(wire.disk.pct), note: wire.disk.pct === null ? "no reading yet" : "alert at 80%", tone: tone(wire.disk.alert) },
    { key: "memory", label: "Memory", value: pct(wire.memory.pct), note: wire.memory.pct === null ? "no reading yet" : "alert at 80%", tone: tone(wire.memory.alert) },
    { key: "deployed", label: "Deployed", value: wire.version ?? "—",
      note: wire.migration ? `database migration ${wire.migration}` : "no reading yet", tone: "neutral" },
    { key: "secrets", label: "Required secrets", value: `${wire.secrets.set_count} of ${wire.secrets.total} set`,
      note: missing.length ? `missing: ${missing.join(", ")}` : "all set", tone: missing.length ? "neg" : "pos" },
    { key: "cron", label: "Cron vs registry", value: cronValue, note: cronNote,
      tone: wire.cron.checked_at === null || wire.cron.stale || !wire.cron.matches ? "warn" : "neutral" },
  ];
  return { tiles, secrets: wire.secrets, backup: { at: wire.backup.at ?? "", alert: wire.backup.alert } };
}

export async function fetchSystem(): Promise<SystemData> {
  return toSystemData(await adminFetch<WireSystemSnapshot>("/system"));
}
