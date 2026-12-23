import type { DueItem, DueStatus, Kind } from "../types";

export const brandMark = "U";

function parsePlainDateUtc(isoDate: string): Date {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

export function formatMonthYear(isoDate: string): string {
  return parsePlainDateUtc(isoDate).toLocaleDateString("en-GB", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function formatDayMonthIst(isoDateTime: string): string {
  return new Date(isoDateTime).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    timeZone: "Asia/Kolkata",
  });
}

export function monthHeader(period: string): string {
  return `${formatMonthYear(period)} files · houses our users hold come first`;
}

export function countsSummary(done: number, total: number, needsLook: number, toDo: number): {
  donePart: string;
  restParts: string[];
} {
  const restParts: string[] = [];
  if (needsLook > 0) {
    restParts.push(`${needsLook} ${needsLook === 1 ? "needs" : "need"} a look`);
  }
  if (toDo > 0) {
    restParts.push(`${toDo} to do`);
  }
  return {
    donePart: `${done} of ${total} done`,
    restParts,
  };
}

export function emptyMonthText(period: string): string {
  return `Everything is in for ${formatMonthYear(period)}.`;
}

export function nextCardTitle(shortName: string, kind: Kind): string {
  return `${shortName} · ${kind}`;
}

export const nowTag = "Now";
export const whatToPickHeading = "What to pick";
export const openPageLabel = "Open page";
export const notOutYetLabel = "Not out yet";

export function nextCardSubtitle(lastMonthCount: number, savedAt: string | null): string | null {
  const parts: string[] = [];
  if (lastMonthCount > 0) {
    parts.push(`${lastMonthCount} ${lastMonthCount === 1 ? "file" : "files"} last month`);
  }
  if (savedAt) {
    parts.push(`saved ${formatDayMonthIst(savedAt)}`);
  }
  return parts.length > 0 ? parts.join(" · ") : null;
}

export function nextCardHintText(pick: string, avoid: string | null): string {
  return avoid ? `${pick} ${avoid}` : pick;
}

function formatKindLabel(kind: Kind): string {
  return kind === "holdings" ? "Holdings" : "Factsheet";
}

export function houseRowSubtitle(item: DueItem): string {
  const kindLabel = formatKindLabel(item.kind);
  if (item.status === "auto_failed") {
    return `${kindLabel} · automatic run failed`;
  }
  const count = item.last_month_files.length;
  if (count === 0) {
    return kindLabel;
  }
  const stillToDo = item.status === "due" || item.status === "late";
  const fileWord = count === 1 ? "file" : "files";
  const suffix = stillToDo && count > 1 ? " last month" : "";
  return `${kindLabel} · ${count} ${fileWord}${suffix}`;
}

export type StatusTone = "ok" | "bad" | "warn" | "muted";

const STATUS_TONES: Record<DueStatus, StatusTone> = {
  due: "muted",
  late: "warn",
  auto_failed: "bad",
  needs_look: "warn",
  saved: "ok",
};

export function houseRowStatus(status: DueStatus, problemCount: number): {
  label: string;
  tone: StatusTone;
} {
  const tone = STATUS_TONES[status];
  if (status === "due") return { label: "to do", tone };
  if (status === "late") return { label: "late", tone };
  if (status === "auto_failed") return { label: "failed", tone };
  if (status === "saved") return { label: "saved", tone };
  return {
    label: `${problemCount} ${problemCount === 1 ? "needs" : "need"} a look`,
    tone,
  };
}
