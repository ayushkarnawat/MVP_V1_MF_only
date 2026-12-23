import type { Intake, Kind, LocalNote, PanelUpload } from "../types";

export interface CollectNumbers {
  missing: string[];
  expected: number;
  got: number;
  hasList: boolean;
  pct: number;
}

export function computeCollectNumbers(
  intake: Intake,
  uploads: PanelUpload[],
  closed: string[],
): CollectNumbers {
  const closedSet = new Set(closed);
  const uploadLabels = new Set(uploads.map((upload) => upload.label));
  const missing = intake.missing_labels.filter(
    (label) => !closedSet.has(label) && !uploadLabels.has(label),
  );
  const expected = intake.expected_labels.filter(
    (label) => !closedSet.has(label),
  ).length;
  const hasList = expected > 0;
  const got = hasList ? Math.max(0, expected - missing.length) : intake.files.length;
  const pct = hasList ? Math.round((got / expected) * 100) : 0;
  return { missing, expected, got, hasList, pct };
}

function parsePlainDateUtc(isoDate: string): Date {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

export function formatFoundDateUtc(isoDate: string): string {
  return parsePlainDateUtc(isoDate).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function collectHeading(shortName: string, kind: Kind): string {
  return `${shortName} · ${kind}`;
}

export const oneFilePerScheme = "One file per scheme";
export const listFromLastMonth = "list from last month";
export const downloadsFolderLabel = "Downloads/Unifolio";
export const whatToPickHeading = "What to pick";
export const keepDownloadingNote =
  'Keep downloading. The check starts when the list is complete, or press "Check what I have".';
export const checkWhatIHaveLabel = "Check what I have";
export const fundWasClosedLabel = "A fund was closed";
export const doneLabel = "Done";
export const startCollectingLabel = "Start collecting";
export const stopLabel = "Stop";

export const receivedStatusLabel = "received";
export const sendingNoteLabel = "sending…";
export const duplicateNoteLabel = "same file sent twice, counted once";
export const missingStatusLabel = "missing";

export function uploadPctLabel(pct: number): string {
  return `${pct}%`;
}

export function fileCountText(count: number): string {
  return `${count} ${count === 1 ? "file" : "files"}`;
}

export function collectCountText(
  hasList: boolean,
  got: number,
  expected: number,
  receivedCount: number,
): string {
  if (!hasList) {
    return fileCountText(receivedCount);
  }
  return `${got} of ${fileCountText(expected)}`;
}

export function collectingTitleText(
  hasList: boolean,
  got: number,
  expected: number,
  receivedCount: number,
): string {
  return `Collecting · ${collectCountText(hasList, got, expected, receivedCount)}`;
}

export function pageOpenInNextTab(shortName: string): string {
  return `${shortName}'s page is open in the next tab. Keep this tab open.`;
}

export function openHousePageLabel(shortName: string): string {
  return `Open ${shortName}'s page`;
}

export function hintBodyText(pick: string, avoid: string | null): string {
  return avoid ? `${pick} ${avoid}` : pick;
}

export function moreFilesSummary(
  hiddenMissing: number,
  hiddenReceived: number,
): string | null {
  const parts: string[] = [];
  if (hiddenMissing > 0) {
    parts.push(`${hiddenMissing} more missing`);
  }
  if (hiddenReceived > 0) {
    parts.push(`${hiddenReceived} more received`);
  }
  return parts.length > 0 ? `+ ${parts.join(" · ")}` : null;
}

export function duplicateLabelsSet(notes: LocalNote[]): Set<string> {
  const labels = new Set<string>();
  for (const note of notes) {
    if (note.kind === "duplicate" && note.label) {
      labels.add(note.label);
    }
  }
  return labels;
}
