/** "2026-03" or "2026-03-05" -> "Mar 2026". */
export function formatAxisMonth(isoDate: string): string {
  const year = isoDate.slice(0, 4);
  const monthIdx = Number(isoDate.slice(5, 7)) - 1;
  const date = new Date(Date.UTC(Number(year), monthIdx, 1));
  return date.toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });
}

/** 1 -> "1st", 2 -> "2nd", 3 -> "3rd", 11 -> "11th", 22 -> "22nd". */
export function ordinal(n: number): string {
  const lastTwo = n % 100;
  if (lastTwo >= 11 && lastTwo <= 13) return `${n}th`;
  const suffix = ({ 1: "st", 2: "nd", 3: "rd" } as Record<number, string>)[n % 10] ?? "th";
  return `${n}${suffix}`;
}
