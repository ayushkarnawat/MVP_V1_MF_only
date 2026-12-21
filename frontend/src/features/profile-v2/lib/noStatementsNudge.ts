export const SNOOZE_DAYS = 3;
const snoozeKey = (memberId: string) => `unifolio:no-statements:snooze:${memberId}`;

export function isSnoozed(memberId: string, now: Date): boolean {
  try {
    const until = localStorage.getItem(snoozeKey(memberId));
    return until !== null && Number(until) > now.getTime();
  } catch {
    return false;
  }
}

export function snooze(memberId: string, now: Date): void {
  try {
    localStorage.setItem(snoozeKey(memberId), String(now.getTime() + SNOOZE_DAYS * 86400000));
  } catch {
    // Storage can be unavailable in a private or restricted browser.
  }
}
