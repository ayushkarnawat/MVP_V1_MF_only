import { u5aCopy } from "./panel/copy/U5a";
import type { DueItem, DueList, DueStatus } from "./panel/types";
import "./intake.css";

interface MonthTableProps {
  due: DueList;
  selected: DueItem | null;
  onSelect: (item: DueItem) => void;
}

const STATUS_CLASS: Record<DueStatus, string> = {
  saved: "amc-o-ok",
  due: "amc-o-w",
  late: "amc-o-n",
  auto_failed: "amc-o-n",
  needs_look: "amc-o-w",
};

export function MonthTable({ due, selected, onSelect }: MonthTableProps) {
  return (
    <div>
      <div className="amc-card">
        <table className="amc-table">
          <thead>
            <tr>
              {u5aCopy.monthHeaders.map((header, index) => (
                <th key={header} scope="col" className={index === 2 ? "amc-r" : undefined}>
                  {header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {due.items.map(item => {
              const isSelected =
                selected !== null &&
                (selected === item ||
                  (selected.amc_name === item.amc_name && selected.kind === item.kind));
              return (
                <tr
                  key={`${item.amc_name}-${item.kind}`}
                  data-testid="amc-table-row"
                  aria-selected={isSelected ? "true" : "false"}
                  className={isSelected ? "amc-row-selected" : undefined}
                >
                  <td className="amc-b6">
                    <button
                      type="button"
                      className="amc-house-btn"
                      data-clickable=""
                      data-effect="open-house"
                      onClick={() => onSelect(item)}
                    >
                      {item.short_name}
                    </button>
                  </td>
                  <td className="amc-sm">{u5aCopy.kindLabel(item.kind)}</td>
                  <td className="amc-r">
                    {item.by_hand ? item.last_month_files.length : u5aCopy.automaticFiles}
                  </td>
                  <td className="amc-sm amc-mu">{u5aCopy.shortPeriod(item.newest_period)}</td>
                  <td>
                    <span className={`amc-oc ${STATUS_CLASS[item.status]}`}>
                      {u5aCopy.dueStatusLabel(item.status, item.problem_count)}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="amc-sm amc-mu amc-table-note">{u5aCopy.autoNote}</div>
    </div>
  );
}
