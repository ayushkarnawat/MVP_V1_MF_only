import { formatIndianInteger } from "../../../lib/format";
import { adminFetch } from "../../lib/adminApi";

export type SpeedWeek = "this" | "last" | "4";

export interface PageSpeedRow {
  key: string;
  page: string;
  part: string;
  average_ms: number;
  max_ms: number;
  slow: number;
  count: number;
  previous_average_ms: number | null;
}

export interface PageSpeedData {
  week: SpeedWeek;
  from: string;
  to: string;
  slow_parts: number;
  total_parts: number;
  slow_requests: number;
  total_requests: number;
  slowest: { part: string; average_ms: number } | null;
  rows: PageSpeedRow[];
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** 15 -> "1.5": one decimal from whole tenths, so nothing is rounded twice. */
export function formatTenths(tenths: number): string {
  return `${Math.floor(tenths / 10)}.${tenths % 10}`;
}

export function formatSpeedMs(ms: number | null | undefined): string {
  if (ms === null || ms === undefined || !Number.isFinite(ms)) return "—";
  const clamped = Math.max(0, ms);
  const tenths = Math.round(clamped / 100);
  if (tenths < 600) {
    return `${formatTenths(tenths)} s`;
  }
  const totalSeconds = Math.round(clamped / 1000);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return seconds ? `${minutes} min ${seconds} s` : `${minutes} min`;
}

function parseIsoDateParts(iso: string): { year: number; month: number; day: number } | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso.trim());
  if (!match) return null;
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  if (!year || month < 1 || month > 12 || day < 1 || day > 31) return null;
  return { year, month, day };
}

export function formatDateRange(from: string, to: string): string {
  const start = parseIsoDateParts(from);
  const end = parseIsoDateParts(to);
  if (!start || !end) return "";
  const startMonth = MONTHS[start.month - 1];
  const endMonth = MONTHS[end.month - 1];
  if (start.year === end.year && start.month === end.month) {
    return `${start.day} to ${end.day} ${endMonth} ${end.year}`;
  }
  if (start.year === end.year) {
    return `${start.day} ${startMonth} to ${end.day} ${endMonth} ${end.year}`;
  }
  return `${start.day} ${startMonth} ${start.year} to ${end.day} ${endMonth} ${end.year}`;
}

export function formatIndianCount(value: number): string {
  return formatIndianInteger(BigInt(Math.trunc(value)));
}

export async function fetchPageSpeed(week: SpeedWeek, signal?: AbortSignal): Promise<PageSpeedData> {
  return adminFetch<PageSpeedData>(`/page-speed?week=${week}`, signal ? { signal } : undefined);
}
