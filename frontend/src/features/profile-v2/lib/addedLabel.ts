import { addMemberCopy } from "@/components/members/addMemberCopy";

export function addedLabel(createdAt: string | null, now: Date): string | null {
  if (createdAt === null) return null;
  const hasTime = /T\d{2}:\d{2}/.test(createdAt);
  const hasZone = /(?:Z|[+-]\d{2}(?::?\d{2})?)$/i.test(createdAt);
  const created = new Date(hasTime && !hasZone ? `${createdAt}Z` : createdAt).getTime();
  if (!Number.isFinite(created)) return null;
  if (now.getTime() - created < 3600000) return addMemberCopy.addedJustNow;
  const istDay = (time: number) => Math.floor((time + 330 * 60000) / 86400000);
  const days = istDay(now.getTime()) - istDay(created);
  if (days === 0) return addMemberCopy.addedToday;
  if (days === 1) return addMemberCopy.addedYesterday;
  return addMemberCopy.addedDaysAgo(days);
}

export function pronouns(): { subject: "they"; possessive: "their" } {
  return { subject: "they", possessive: "their" };
}
