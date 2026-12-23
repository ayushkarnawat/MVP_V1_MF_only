import { formatMonthYear } from "./U1";
import { hintBodyText } from "./U2";

export const u5bCopy = {
  tabs: [
    { value: "month" as const, label: "This month" },
    { value: "history" as const, label: "History" },
    { value: "collector" as const, label: "Collector" },
  ],
  tabsAriaLabel: "Data pipelines",
  monthSelectLabel: "Month",
  monthOption(period: string): string {
    return `${formatMonthYear(period)} files`;
  },
  pageTitle: "Data pipelines",
  monthSubtitle(done: number, total: number, period: string): string {
    return `${done} of ${total} done for ${formatMonthYear(period)}. Click a house to load its files.`;
  },
  historyTitle: "History",

  panelTitle: "Load files",
  busyElsewhereText: "Another tab is collecting already.",
  howToLoadLabel: "How to load",
  collectWayLabel: "Collect",
  dropWayLabel: "Drop files",
  chosenLabel: "chosen",

  houseSubtitle(period: string, lastMonthCount: number): string {
    const month = formatMonthYear(period);
    if (lastMonthCount === 0) return month;
    const fileWord = lastMonthCount === 1 ? "file" : "files";
    return `${month} · ${lastMonthCount} ${fileWord} last month`;
  },

  dropStep1Title: "1 · GET THE FILES",
  dropStep2Title: "2 · DROP THEM HERE",
  dropStep3Title: "3 · CHECK",
  dropStep3Empty: "Starts when the files are in. Nothing is saved before you press Save.",

  choosePickText(pick: string, avoid: string | null): string {
    const lowered =
      pick.length >= 2 && /[a-z]/.test(pick[1])
        ? pick[0].toLowerCase() + pick.slice(1)
        : pick;
    return `Choose ${hintBodyText(lowered, avoid)}`;
  },

  dropTitle: "Drop files or a ZIP",
  dropHintPrefix: "xlsx, xls, zip or pdf · up to 60 MB each · or ",
  dropChooseFiles: "choose files",
};
