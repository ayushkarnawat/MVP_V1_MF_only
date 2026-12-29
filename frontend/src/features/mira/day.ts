import type { Lang } from "./types";

/** "29 Dec 2026" from a date or a time stamp. Anything unreadable stays as it is. */
export function dayOf(value: string, lang: Lang = "en"): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString(lang === "hi" ? "hi-IN" : "en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata" });
}
