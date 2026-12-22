const TIME_ZONE = "Asia/Kolkata";

function formatDayMonth(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    timeZone: TIME_ZONE,
  });
}

function formatDayMonthYear(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: TIME_ZONE,
  });
}

function formatUtcDayMonthYear(date: Date): string {
  return date.toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

export const collectorCopy = {
  title: "Collector",
  subtitle:
    "The Chrome extension that sends the files you download. It never reads anything else.",
  thisBrowserTitle: "This browser",
  browserState: (
    state: "not_installed" | "installed" | "connected" | "expired",
    expiresAt: string | null,
  ): string => {
    switch (state) {
      case "not_installed":
        return "The Collector is not installed in this browser.";
      case "installed":
        return "The Collector is installed. It is not connected yet.";
      case "connected":
        return expiresAt
          ? `This browser is connected until ${formatDayMonthYear(expiresAt)}.`
          : "This browser is connected.";
      case "expired":
        return "This browser is no longer connected.";
    }
  },
  connectAction: (state: "installed" | "expired"): string =>
    state === "expired" ? "Connect again" : "Connect this browser",
  whatConnectingDoesLead: "What connecting does.",
  whatConnectingDoesBody:
    "Gives this browser its own key. The key can read the due list and send files. It cannot see users, portfolios or other Admin pages. It ends after 90 days, or when you revoke it here.",
  columns: {
    browser: "Browser",
    connected: "Connected",
    lastUsed: "Last used",
    filesThisMonth: "Files this month",
  },
  connectedDate: (iso: string): string => formatDayMonth(iso),
  lastUsed: (iso: string | null, today: string): string => {
    if (!iso) return "–";
    const usedDate = new Date(iso);
    const usedKey = formatDayMonthYear(iso);
    const todayDate = new Date(`${today}T00:00:00Z`);
    const todayKey = formatUtcDayMonthYear(todayDate);
    if (usedKey === todayKey) {
      const time = usedDate.toLocaleTimeString("en-GB", {
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
        timeZone: TIME_ZONE,
      });
      return `Today ${time}`;
    }
    const yesterdayDate = new Date(todayDate);
    yesterdayDate.setUTCDate(yesterdayDate.getUTCDate() - 1);
    if (usedKey === formatUtcDayMonthYear(yesterdayDate)) {
      return "Yesterday";
    }
    return formatDayMonth(iso);
  },
  filesCount: (count: number): string =>
    count === 1 ? "1 file" : `${count} files`,
  revokeButton: "Revoke",
  revokedOn: (iso: string): string => `Revoked ${formatDayMonth(iso)}`,
  revokeDialogQuestion: (name: string): string => `Disconnect ${name}?`,
  revokeDialogConfirm: "Revoke",
  revokeDialogCancel: "Cancel",
};
