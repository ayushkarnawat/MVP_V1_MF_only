import { NT } from "./notificationsCopy";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAY = 86_400_000;
const IST_OFFSET = 330 * 60_000;

export function formatNotificationTime(iso: string, now: Date): string {
  const timestamp = new Date(iso).getTime();
  const elapsed = now.getTime() - timestamp;
  if (!Number.isFinite(timestamp) || elapsed < 0) return NT.justNow;
  // The product's dates and quiet hours use IST, independent of browser timezone.
  const date = new Date(timestamp + IST_OFFSET);
  const today = new Date(now.getTime() + IST_OFFSET);
  const daysAgo = Math.floor(today.getTime() / DAY) - Math.floor(date.getTime() / DAY);
  if (daysAgo === 0) return `${Math.max(1, Math.floor(elapsed / 3_600_000))} h ago`;
  if (daysAgo === 1) return "Yesterday";
  const label = `${date.getUTCDate()} ${MONTHS[date.getUTCMonth()]}`;
  return date.getUTCFullYear() === today.getUTCFullYear() ? label : `${label} ${date.getUTCFullYear()}`;
}
