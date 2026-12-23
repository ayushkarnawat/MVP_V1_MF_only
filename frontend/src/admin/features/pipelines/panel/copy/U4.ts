import type { FileResult, Kind, LocalNote } from "../types";

function parsePlainDateUtc(isoDate: string): Date {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

function formatFullDateUtc(isoDate: string): string {
  return parsePlainDateUtc(isoDate).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

function formatDayMonthUtc(isoDate: string): string {
  return parsePlainDateUtc(isoDate).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  });
}

function formatMonthYearUtc(isoDate: string): string {
  return parsePlainDateUtc(isoDate).toLocaleDateString("en-GB", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

export type ProblemTone = "bad" | "warn" | "muted";

export interface ProblemCopy {
  title: string;
  note: string | null;
  tone: ProblemTone;
  canRetry?: boolean;
}

export const problemsHeaderSubtitle = "What the Collector stopped, so nothing wrong is saved";
export const whatToDoHeading = "What to do";
export const openPageAgainLabel = "Open page again";
export const tryAgainLabel = "Try again";

export function problemsHeaderTitle(shortName: string, kind: Kind): string {
  return `${shortName} · ${kind}`;
}

export function whatToDoBody(period: string): string {
  return `Open the page again and choose ${formatMonthYearUtc(period)} in the month list.`;
}

export function saveGoodFilesLabel(count: number): string {
  return `Save the ${count} good ${count === 1 ? "file" : "files"}`;
}

export function fileProblemCopy(
  result: FileResult,
  name: string,
  dateFound: string | null,
  otherHouse: string | null,
  house: string,
  period: string,
): ProblemCopy | null {
  if (result === "ok" || result === "received") {
    return null;
  }
  if (result === "wrong_month") {
    const foundText = dateFound ? formatFullDateUtc(dateFound) : "";
    return {
      title: "Another month",
      note: `${name} says ${foundText}. We need ${formatDayMonthUtc(period)}.`,
      tone: "bad",
    };
  }
  if (result === "wrong_house") {
    return {
      title: `This is ${otherHouse ?? ""}'s file. You are loading ${house}.`,
      note: null,
      tone: "bad",
    };
  }
  if (result === "no_table") {
    return {
      title: "No holdings table",
      note: `${name} looks like a notice.`,
      tone: "bad",
    };
  }
  return {
    title: "New layout we cannot read yet",
    note: `${name} is kept on our server and we are alerted. No need to download it again.`,
    tone: "warn",
  };
}

export function noteProblemCopy(note: LocalNote, house: string): ProblemCopy {
  if (note.kind === "duplicate") {
    return {
      title: "Same file again",
      note: `${note.name} is identical to the file above. Skipped.`,
      tone: "muted",
    };
  }
  if (note.kind === "not_from_site") {
    return {
      title: `Not from ${house}'s site`,
      note: `${note.name} came from another website. Not read, not sent.`,
      tone: "muted",
    };
  }
  if (note.kind === "too_large") {
    return {
      title: `${note.name} is larger than 60 MB.`,
      note: null,
      tone: "bad",
    };
  }
  if (note.kind === "wrong_type") {
    return {
      title: `${note.name} is not an xlsx, xls, zip or pdf file.`,
      note: null,
      tone: "bad",
    };
  }
  return {
    title: `${note.name} was not sent.`,
    note: null,
    tone: "warn",
    canRetry: true,
  };
}

export type NoticeKind =
  | "offline"
  | "key"
  | "folder"
  | "folder_again"
  | "waiting"
  | "checking"
  | "stopped"
  | "address";

export interface NoticeCopy {
  text: string;
  actionLabel: string | null;
  declineLabel?: string;
}

export function noticeCopy(kind: NoticeKind, house?: string, fileCount?: number): NoticeCopy {
  if (kind === "offline") {
    return {
      text: "Our server cannot be reached. Your files stay in the folder.",
      actionLabel: "Send waiting files",
    };
  }
  if (kind === "key") {
    return {
      text: "This browser is no longer connected.",
      actionLabel: "Connect again",
    };
  }
  if (kind === "folder") {
    return {
      text: "Choose the folder Downloads/Unifolio.",
      actionLabel: "Choose folder",
    };
  }
  if (kind === "folder_again") {
    return {
      text: "Chrome needs your permission for the folder again.",
      actionLabel: "Allow",
    };
  }
  if (kind === "waiting") {
    return {
      text: "Waiting for another check to finish.",
      actionLabel: null,
    };
  }
  if (kind === "checking") {
    const count = fileCount ?? 0;
    return {
      text: `Checking ${count} ${count === 1 ? "file" : "files"}…`,
      actionLabel: null,
    };
  }
  if (kind === "stopped") {
    return {
      text: "The check stopped.",
      actionLabel: "Check again",
    };
  }
  return {
    text: `Is this from ${house ?? ""}?`,
    actionLabel: "Yes",
    declineLabel: "No",
  };
}

export const settingsCopy = {
  environmentGroupLabel: "Environment",
  stagingLabel: "Staging",
  productionLabel: "Production",
  folderButtonLabel: "Folder",
  disconnectButtonLabel: "Disconnect this browser",
} as const;
