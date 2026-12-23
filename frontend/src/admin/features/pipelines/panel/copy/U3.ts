import type { CheckResult, Intake, Kind } from "../types";

export type CheckTone = "ok" | "warn";

export interface CheckLineItem {
  key: string;
  tone: CheckTone;
  title: string;
  notes: string[];
}

export interface CheckSummaryBox {
  tone: CheckTone;
  title: string;
  body: string | null;
}

const BYTES_PER_KB = 1024;
const BYTES_PER_MB = 1048576;

function parsePlainDateUtc(isoDate: string): Date {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

export function formatFullDateUtc(isoDate: string): string {
  return parsePlainDateUtc(isoDate).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function formatTimeIst(isoDateTime: string): string {
  return new Date(isoDateTime).toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "Asia/Kolkata",
  });
}

export function formatFileSize(bytes: number): string {
  if (bytes < BYTES_PER_MB) {
    return `${Math.round(bytes / BYTES_PER_KB)} KB`;
  }
  const tenths = Math.round((bytes * 10) / BYTES_PER_MB);
  const whole = Math.floor(tenths / 10);
  const frac = tenths % 10;
  return `${whole}.${frac} MB`;
}

export function checkHeadTitle(shortName: string, kind: Kind): string {
  return `${shortName} · ${kind}`;
}

export function checkHeadSubtitle(intake: Intake): string {
  if (intake.files.length === 1) {
    const file = intake.files[0];
    return `${file.name} · ${formatFileSize(file.size)}`;
  }
  return `${intake.files.length} files · checked just now`;
}

/** Every file came from a page of the house, as the browser saw it. A dropped file has no page. */
function fromHouseSite(intake: Intake, hosts: string[]): boolean {
  return intake.files.length > 0 && intake.files.every(file => {
    try {
      const host = new URL(file.page_url ?? "").hostname;
      return hosts.some(value => host === value.toLowerCase() || host.endsWith(`.${value.toLowerCase()}`));
    } catch { return false; }
  });
}

export function buildCheckLines(intake: Intake, result: CheckResult, hosts: string[]): CheckLineItem[] {
  const lines: CheckLineItem[] = [];
  const multi = intake.files.length > 1;

  if (intake.source === "extension") {
    if (fromHouseSite(intake, hosts)) lines.push({
      key: "site",
      tone: "ok",
      title: `Downloaded from ${intake.short_name}'s own site`,
      notes: ["Address matches the list for this house"],
    }, {
      key: "folder",
      tone: "ok",
      title: "Read from Downloads/Unifolio",
      notes: ["The file you saved. No second request to the site."],
    });
    lines.push({
      key: "received",
      tone: "ok",
      title: "Received by our server",
      notes: ["First time seen"],
    });
  }

  const dateText = formatFullDateUtc(result.date_found ?? intake.period);
  const dateFromName = result.date_from === "file_name";
  lines.push({
    key: "date",
    tone: dateFromName ? "warn" : "ok",
    title: multi ? "Date inside the files" : "Date inside the file",
    notes: [
      dateFromName
        ? `No date inside the file. Taken from its name: ${dateText}.`
        : multi
          ? `${dateText} in all ${intake.files.length}`
          : `${dateText}, the month we need`,
    ],
  });

  const matchedNote =
    result.last_month_matched !== null
      ? `${result.matched} · last month ${result.last_month_matched}`
      : `${result.matched} · no earlier month to compare`;
  lines.push({
    key: "matched",
    tone: result.blockers.includes("few_matched") ? "warn" : "ok",
    title: "Schemes matched",
    notes: [matchedNote],
  });

  if (intake.kind === "holdings") {
    if (result.weight_failures.length === 0) {
      lines.push({
        key: "weights",
        tone: "ok",
        title: "Weights add up",
        notes: ["All schemes total 90 to 101%"],
      });
    } else {
      lines.push({
        key: "weights",
        tone: "warn",
        title: "Weights do not add up",
        notes: result.weight_failures.map((failure) =>
          failure.file_total !== null
            ? `${failure.scheme} totals ${failure.our_total}%; the file says ${failure.file_total}%`
            : `${failure.scheme} totals ${failure.our_total}%`
        ),
      });
    }
  }

  if (intake.source !== "extension" || result.unmatched.length > 0) {
    lines.push({
      key: "unmatched",
      tone: result.unmatched.length > 0 ? "warn" : "ok",
      title: "Sheets that did not match",
      notes: [
        result.unmatched.length === 0
          ? "None"
          : `${result.unmatched.length}: ${result.unmatched.map((item) => item.sheet).join(", ")}`,
      ],
    });
  }

  return lines;
}

/** Shown above the usual box, because saving here loses data that Remove cannot bring back. */
export function replacesBox(result: CheckResult): CheckSummaryBox | null {
  return result.blockers.includes("replaces_other_source") ? {
    tone: "warn",
    title: "This replaces holdings already saved",
    body: "Some of these funds already have this month's holdings from another source. If you remove this save later, the earlier holdings do not come back.",
  } : null;
}

export function checkSummaryBox(result: CheckResult, autoSaveOn: boolean): CheckSummaryBox | null {
  const failureCount = result.weight_failures.length;
  if (failureCount === 1) {
    return {
      tone: "warn",
      title: "One fund needs a look",
      body: "It keeps last month's holdings if you save the others.",
    };
  }
  if (failureCount > 1) {
    return {
      tone: "warn",
      title: `${failureCount} funds need a look`,
      body: "They keep last month's holdings if you save the others.",
    };
  }
  if (result.blockers.length === 0) {
    return {
      tone: "ok",
      title: "All green",
      body: autoSaveOn
        ? null
        : "In the first month you press Save. After that a house like this saves by itself.",
    };
  }
  return null;
}

export function checkSaveLabel(kind: Kind, result: CheckResult): string {
  if (result.weight_failures.length > 0) {
    return "Save the others";
  }
  const unit = kind === "factsheet" ? "funds" : "schemes";
  return `Save ${result.matched} ${unit}`;
}

export const seeSheetsLabel = "See every sheet";
export const cancelLabel = "Cancel";
export const backLabel = "Back";

export const sheetColumns = ["File", "Sheet", "Scheme", "Holdings", "Total"] as const;
export const missingCellValue = "–";

export function formatSheetTotal(total: string | null): string {
  return total !== null ? `${total}%` : missingCellValue;
}

export const savedTitle = "Saved";
export const savedSubtitle = "Members see the new month after the morning run";
export const savedFooterNote = "Saved the wrong thing? Open History in the Admin page and press Remove.";
export const openHistoryLabel = "Open History";
export const clearFolderLabel = "Clear this month's folder";
export const deleteLabel = "Delete";

export function nextHouseLabel(shortName: string): string {
  return `Next: ${shortName}`;
}

export function clearFolderPrompt(count: number): string {
  const fileWord = count === 1 ? "file" : "files";
  return `Delete the ${count} sent ${fileWord} from this month's folder?`;
}

export function savedRowSubtitle(intake: Intake): string {
  if (intake.saved_at) {
    const parts = [formatTimeIst(intake.saved_at)];
    if (intake.files.length > 1) {
      parts.push(`${intake.files.length} files`);
    }
    const unit = intake.kind === "factsheet" ? "funds" : "schemes";
    parts.push(`${intake.saved_count ?? 0} ${unit}`);
    return parts.join(" · ");
  }
  return `${formatTimeIst(intake.created_at)} · ${intake.files.length} of ${intake.expected_labels.length} files`;
}

export function savedRowStatus(intake: Intake): { label: string; tone: "ok" | "warn" } {
  if (intake.saved_at) {
    return { label: "saved", tone: "ok" };
  }
  const waiting = Math.max(0, intake.expected_labels.length - intake.files.length);
  return { label: `${waiting} waiting`, tone: "warn" };
}
