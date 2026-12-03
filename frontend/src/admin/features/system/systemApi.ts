import { adminFetch } from "../../lib/adminApi";
import type { TodayTile } from "../../lib/adminTypes";
export interface SystemData { tiles: TodayTile[]; secrets: { set_count: number; total: number; missing: string[] }; backup: { at: string; alert: boolean } }
export function fetchSystem(): Promise<SystemData> { return adminFetch("/system"); }
