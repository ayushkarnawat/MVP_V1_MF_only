import type { ReactNode } from "react";
import { Segmented } from "../../ui/Segmented";
import { MonthTable } from "./MonthTable";
import { u5bCopy } from "./panel/copy/U5b";
import type { DueItem, DueList } from "./panel/types";
import "./pipelinesView.css";

export type PipelinesTab = "month" | "history" | "collector";

export interface PipelinesViewProps {
  tab: PipelinesTab;
  onTab: (tab: PipelinesTab) => void;
  month: string | null;
  months: string[];
  onMonth: (month: string) => void;
  due: DueList | null;
  selected: DueItem | null;
  onSelect: (item: DueItem) => void;
  panel: ReactNode;
  children?: ReactNode;
}

export function PipelinesView({
  tab,
  onTab,
  month,
  months,
  onMonth,
  due,
  selected,
  onSelect,
  panel,
  children,
}: PipelinesViewProps) {
  return (
    <div className="amc-pipelines-page" data-testid="amc-page">
      <div className="amc-topbar">
        <Segmented
          value={tab}
          onChange={onTab}
          items={u5bCopy.tabs}
          ariaLabel={u5bCopy.tabsAriaLabel}
        />

        <span className="amc-month-wrap">
          <svg
            viewBox="0 0 24 24"
            width="16"
            height="16"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <rect x="3" y="5" width="18" height="16" rx="2" />
            <path d="M3 10h18M8 3v4M16 3v4" />
          </svg>
          <span className="amc-month-label">{month ? u5bCopy.monthOption(month) : ""}</span>
          <svg
            viewBox="0 0 24 24"
            width="16"
            height="16"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="m6 9 6 6 6-6" />
          </svg>
          <select
            className="amc-month-select"
            aria-label={u5bCopy.monthSelectLabel}
            data-testid="amc-month"
            value={month ?? ""}
            onChange={(event) => onMonth(event.target.value)}
          >
            {months.map((value) => (
              <option key={value} value={value}>
                {u5bCopy.monthOption(value)}
              </option>
            ))}
          </select>
        </span>
      </div>

      {tab === "month" ? (
        <>
          <div className="amc-ph">
            <h1 className="amc-h1">{u5bCopy.pageTitle}</h1>
            {due ? (
              <div className="amc-sub">
                {u5bCopy.monthSubtitle(due.done, due.total, due.period)}
              </div>
            ) : null}
          </div>

          {due ? (
            <div className={panel ? "amc-table-slot amc-table-with-panel" : "amc-table-slot"}>
              <MonthTable due={due} selected={selected} onSelect={onSelect} />
            </div>
          ) : null}

          {panel}
        </>
      ) : null}

      {tab === "history" ? (
        <>
          <div className="amc-ph">
            <h1 className="amc-h1">{u5bCopy.historyTitle}</h1>
          </div>
          {children}
        </>
      ) : null}

      {tab === "collector" ? children : null}
    </div>
  );
}
