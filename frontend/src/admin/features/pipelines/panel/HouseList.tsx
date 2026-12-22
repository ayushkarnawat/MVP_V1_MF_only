import { NextHouse } from "./NextHouse";
import { countsSummary, emptyMonthText, houseRowStatus, houseRowSubtitle, monthHeader } from "./copy/U1";
import type { DueItem, DueList } from "./types";
import "./panel.css";

export interface HouseListProps {
  due: DueList;
  onOpen: (item: DueItem) => void;
  onOpenPage: (item: DueItem) => void;
  onNotOutYet: (item: DueItem) => void;
}

const NEXT_STATUSES = new Set<DueItem["status"]>(["due", "late", "auto_failed"]);

export function HouseList({ due, onOpen, onOpenPage, onNotOutYet }: HouseListProps) {
  const pct = due.total > 0 ? Math.round((due.done / due.total) * 100) : 0;
  const counts = countsSummary(due.done, due.total, due.needs_look, due.to_do);
  const nextItem = due.items.find((item) => NEXT_STATUSES.has(item.status)) ?? null;
  const otherItems = nextItem ? due.items.filter((item) => item !== nextItem) : due.items;

  return (
    <>
      <div className="amc-sec">
        <div className="amc-mu2">{monthHeader(due.period)}</div>
        <div
          className="amc-prog"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={pct}
          data-testid="amc-panel-progress"
        >
          <i className="amc-prog-fill" style={{ width: `${pct}%` }} />
        </div>
        <div className="amc-mu2 amc-counts">
          <b className="amc-counts-done">{counts.donePart}</b>
          {counts.restParts.map((part) => ` · ${part}`).join("")}
        </div>
        {due.items.length === 0 ? <div className="amc-hint">{emptyMonthText(due.period)}</div> : null}
      </div>

      {nextItem ? <NextHouse item={nextItem} onOpenPage={onOpenPage} onNotOutYet={onNotOutYet} /> : null}

      {otherItems.length > 0 ? (
        <div className="amc-sec amc-sec-list">
          {otherItems.map((item) => {
            const status = houseRowStatus(item.status, item.problem_count);
            return (
              <button
                key={`${item.amc_name}-${item.kind}`}
                type="button"
                data-clickable=""
                data-effect="open-house"
                onClick={() => onOpen(item)}
                data-testid="amc-house-row"
                className="amc-er"
              >
                <div className="amc-er-main">
                  <div className="amc-er-name">{item.short_name}</div>
                  <div className="amc-mu2">{houseRowSubtitle(item)}</div>
                </div>
                <span className={`amc-er-status amc-tone-${status.tone}`}>{status.label}</span>
              </button>
            );
          })}
        </div>
      ) : null}
    </>
  );
}
