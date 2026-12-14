const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
// The API sends naive UTC from SQLite and offset-aware UTC from Postgres; a naive value
// must not be read in the browser's own zone, so both are read as UTC.
export const asUtc = (iso: string) => (/T/.test(iso) && !/([zZ]|[+-]\d\d:?\d\d)$/.test(iso) ? `${iso}Z` : iso);
const ist = (iso: string) => new Date(Date.parse(asUtc(iso)) + 330 * 60_000);
const pad = (value: number) => String(value).padStart(2, "0");
const dayLabel = (date: Date) => `${date.getUTCDate()} ${MONTHS[date.getUTCMonth()]}`;

export function formatClock(iso: string): string {
  const date = ist(iso);
  return `${pad(date.getUTCHours())}:${pad(date.getUTCMinutes())}`;
}
export function formatStamp(iso: string): string { return `${dayLabel(ist(iso))} ${formatClock(iso)}`; }
export function formatLongDate(iso: string): string {
  const date = ist(iso);
  return `${DAYS[date.getUTCDay()]} ${dayLabel(date)} ${date.getUTCFullYear()}, ${formatClock(iso)} IST`;
}
export function relativeDay(iso: string, nowIso: string): string {
  const date = ist(iso);
  const delta = Math.floor(date.getTime() / 86_400_000) - Math.floor(ist(nowIso).getTime() / 86_400_000);
  return delta === 0 ? "Today" : delta === -1 ? "Yesterday" : delta === 1 ? "Tomorrow" : dayLabel(date);
}
export function formatTook(seconds: number | null): string {
  if (seconds === null) return "—";
  const total = Math.max(0, Math.floor(seconds));
  const minutes = Math.floor(total / 60);
  const rest = total % 60;
  return minutes ? `${minutes} m${rest ? ` ${rest} s` : ""}` : `${rest} s`;
}
