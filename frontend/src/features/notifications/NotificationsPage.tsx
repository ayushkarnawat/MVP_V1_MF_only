import { useState } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { useAppNavigate } from "../../shell/nav/useAppNavigate";
import { NotificationRow } from "./NotificationRow";
import { NT } from "./notificationsCopy";
import { useNotifications } from "./useNotifications";
import type { NotificationItem } from "./types";
import styles from "./notifications.module.css";

type FilterMode = "all" | "unread";

export function NotificationsPage() {
  const [filter, setFilter] = useState<FilterMode>("all");
  const navigate = useAppNavigate();
  const { items, unread, status, markRead, markAllRead, reload } = useNotifications();

  const visibleItems = filter === "unread" ? items.filter(item => item.read_at === null) : items;

  const handleOpenItem = async (item: NotificationItem) => {
    if (!item.read_at) {
      await markRead(item.id);
    }
    if (item.link) {
      navigate(item.link);
    }
  };

  return (
    <div data-testid="mf-nt-page" className={styles.page}>
      <div className={styles.pageHeader}>
        <div>
          <h1 className={styles.pageTitle}>{NT.pageTitle}</h1>
          <p className={styles.pageSub}>{NT.pageSub}</p>
        </div>
        <div className={styles.pageActions}>
          <div className={styles.seg}>
            <button
              type="button"
              data-testid="mf-nt-filter-all"
              data-clickable
              data-effect="filter-notifications-all"
              aria-pressed={filter === "all"}
              onClick={() => setFilter("all")}
              className={styles.segBtn}
            >
              {NT.filterAll}
            </button>
            <button
              type="button"
              data-testid="mf-nt-filter-unread"
              data-clickable
              data-effect="filter-notifications-unread"
              aria-pressed={filter === "unread"}
              onClick={() => setFilter("unread")}
              className={styles.segBtn}
            >
              {NT.filterUnread(unread)}
            </button>
          </div>
          <button
            type="button"
            data-testid="mf-nt-page-mark-all"
            data-clickable
            data-effect="mark-all-read"
            onClick={() => void markAllRead()}
            className={styles.outlineBtn}
          >
            {NT.pageMarkAll}
          </button>
        </div>
      </div>

      <div className={styles.pageCard}>
        {status === "loading" && (
          <div role="status" aria-label={NT.pageTitle}>
            {[0, 1, 2, 3, 4].map(idx => (
              <div key={idx} className={styles.skeletonRow}>
                <Skeleton className="h-8 w-8 rounded-[10px]" />
                <div className={styles.middle}>
                  <Skeleton className="h-3.5 w-3/4" />
                  <Skeleton className="mt-1.5 h-3 w-1/2" />
                </div>
              </div>
            ))}
          </div>
        )}

        {status === "error" && (
          <div role="alert" className={styles.stateBox}>
            <div className={styles.errorText}>{NT.loadError}</div>
            <button
              type="button"
              data-testid="mf-nt-page-retry"
              data-clickable
              data-effect="retry-notifications"
              onClick={reload}
              className={styles.linkBtn}
            >
              {NT.retry}
            </button>
          </div>
        )}

        {status === "ready" && visibleItems.length === 0 && (
          <div data-testid="mf-nt-page-empty" className={styles.stateBox}>
            <div className={styles.emptyTitle}>{NT.emptyTitle}</div>
            <div className={styles.emptySub}>{NT.caughtUp}</div>
          </div>
        )}

        {status === "ready" && visibleItems.length > 0 && (
          <ul className={styles.pageList}>
            {visibleItems.map(item => (
              <li key={item.id}>
                <NotificationRow
                  item={item}
                  variant="page"
                  onOpen={handleOpenItem}
                />
              </li>
            ))}
          </ul>
        )}
      </div>

      <p className={styles.standardLine}>{NT.standardLine}</p>
    </div>
  );
}

export default NotificationsPage;
