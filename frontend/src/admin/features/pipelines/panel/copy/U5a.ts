import type { DueStatus, Intake, Kind, Source } from "../types";

const IST = "Asia/Kolkata";

function asUtc(iso: string): string {
  return /T/.test(iso) && !/([zZ]|[+-]\d\d:?\d\d)$/.test(iso) ? `${iso}Z` : iso;
}

function parsePlainDateUtc(ymd: string): Date {
  const [year, month, day] = ymd.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

function previousMonthName(ymd: string): string {
  const [year, month] = ymd.split("-").map(Number);
  return new Date(Date.UTC(year, month - 2, 1)).toLocaleDateString("en-GB", {
    month: "long",
    timeZone: "UTC",
  });
}

export const u5aCopy = {
  monthHeaders: ["Fund house", "What", "Files last month", "Newest", "Status"] as const,
  autoNote: "Automatic houses appear only when they are late or failed.",
  automaticFiles: "automatic",
  emptyPeriod: "—",

  kindLabel(kind: Kind): string {
    return kind === "holdings" ? "Holdings" : "Factsheet";
  },

  shortPeriod(ymd: string | null): string {
    if (!ymd) return "—";
    return parsePlainDateUtc(ymd).toLocaleDateString("en-GB", {
      month: "short",
      year: "numeric",
      timeZone: "UTC",
    });
  },

  longPeriod(ymd: string): string {
    return parsePlainDateUtc(ymd).toLocaleDateString("en-GB", {
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: "UTC",
    });
  },

  dueStatusLabel(status: DueStatus, problemCount: number): string {
    switch (status) {
      case "saved":
        return "Saved";
      case "due":
        return "Due";
      case "late":
        return "Late";
      case "auto_failed":
        return "Automatic run failed";
      case "needs_look":
        return `${problemCount} needs a look`;
    }
  },

  historyTitle: "History",
  historySubtitle: "Every file from every route, who sent it and what it saved.",
  historyHeaders: ["Time", "House", "Files", "Came through", "Result"] as const,
  historyActionsLabel: "Actions",
  removeButton: "Remove",
  openButton: "Open",

  historyTime(iso: string, today: string): string {
    const date = new Date(asUtc(iso));
    const istDate = date.toLocaleDateString("en-CA", { timeZone: IST });
    const time = date.toLocaleTimeString("en-GB", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      timeZone: IST,
    });
    if (istDate === today) return time;
    const dayMonth = date.toLocaleDateString("en-GB", {
      day: "numeric",
      month: "short",
      timeZone: IST,
    });
    return `${dayMonth} ${time}`;
  },

  historyHouse(row: Intake): string {
    return `${row.short_name} · ${row.kind}`;
  },

  historyFiles(row: Intake): string {
    const count = row.files.length;
    if (row.status === "open" && row.expected_labels.length > 0) {
      return `${count} of ${row.expected_labels.length} files`;
    }
    return `${count} ${count === 1 ? "file" : "files"}`;
  },

  sourceLabel(source: Source): string {
    switch (source) {
      case "extension":
        return "Collector · Chrome";
      case "admin_collect":
        return "Collector · Admin";
      case "admin_drop":
        return "Dropped";
    }
  },

  historyResult(row: Intake): { label: string; tone: "ok" | "warn" | "muted" } {
    if (row.status === "saved") {
      const count = row.saved_count ?? 0;
      const unit = row.kind === "holdings"
        ? (count === 1 ? "scheme" : "schemes")
        : (count === 1 ? "fund" : "funds");
      return { label: `Saved · ${count} ${unit}`, tone: "ok" };
    }
    if (row.status === "removed") {
      return {
        label: row.removed_reason ? `Removed: ${row.removed_reason}` : "Removed",
        tone: "muted",
      };
    }
    if (row.status === "open" || row.missing_labels.length > 0) {
      const missing = row.missing_labels.length;
      return {
        label: `${missing} ${missing === 1 ? "file" : "files"} waiting`,
        tone: "warn",
      };
    }
    if (row.status === "needs_look") {
      return { label: "Needs a look", tone: "warn" };
    }
    if (row.status === "ready") {
      return { label: "Ready to save", tone: "ok" };
    }
    if (row.status === "checking") {
      return { label: "Checking", tone: "muted" };
    }
    return { label: "Cancelled", tone: "muted" };
  },

  removeTitle: "Remove this month?",
  closeLabel: "Close",
  reasonLabel: "Reason",
  cancelButton: "Cancel",

  removeSubtitle(intake: Intake): string {
    return `${intake.short_name} · ${intake.kind} · ${this.longPeriod(intake.period)}`;
  },

  removeBody(kind: Kind, period: string): string {
    const prevMonth = previousMonthName(period);
    if (kind === "factsheet") {
      return `Members see the ${prevMonth} managers and ratios of these funds again after the next morning run. Benchmark names stay.`;
    }
    return `Members see the ${prevMonth} holdings of these funds again after the next morning run. The files stay stored, so you can check and save them again.`;
  },
};
