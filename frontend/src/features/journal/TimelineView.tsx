import { formatDate } from "../../lib/format";
import { journalCopy as copy } from "./journalCopy";
import styles from "./journalExtras.module.css";
import type { TimelineEvent } from "./types";

export interface TimelineViewProps {
  events: TimelineEvent[];
}

export function TimelineView({ events }: TimelineViewProps) {
  return (
    <div className={styles.timeline} role="list" aria-label={copy.NEW_timeline}>
      {events.map((event) => (
        <div key={event.id} className={styles.timelineRow} role="listitem" data-testid="mf-02-timeline-row">
          <div className={styles.timelineMain}>
            <span className={styles.timelineDate}>{formatDate(event.occurred_on)}</span>
            <span className={styles.timelineText}>{event.text}</span>
          </div>
          {event.from_history ? (
            <span className={styles.historyBadge}>{copy.NEW_fromHistory}</span>
          ) : null}
        </div>
      ))}
    </div>
  );
}
