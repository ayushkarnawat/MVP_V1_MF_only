import { useEffect, useRef } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { paths } from "../../shell/nav/paths";
import { useAppNavigate } from "../../shell/nav/useAppNavigate";
import { NotificationRow } from "./NotificationRow";
import { NT } from "./notificationsCopy";
import type { NotificationItem } from "./types";
import styles from "./notifications.module.css";

export interface NotificationsPopoverProps {
  items: NotificationItem[];
  status?: "loading" | "ready" | "error";
  onMarkAll: () => void | Promise<void>;
  onOpen: (item: NotificationItem) => void | Promise<void>;
  onNavigate?: (path: string) => void;
  onRetry?: () => void;
  now?: Date;
}

export function NotificationsPopover({
  items,
  status = "ready",
  onMarkAll,
  onOpen,
  onNavigate,
  onRetry,
  now,
}: NotificationsPopoverProps) {
  const popoverRef = useRef<HTMLDivElement>(null);
  const appNavigate = useAppNavigate();
  const navigate = onNavigate ?? appNavigate;
  const hasUnread = status === "ready" && items.some(item => item.read_at === null);

  useEffect(() => {
    popoverRef.current?.focus();
  }, []);

  return (
    <div
      ref={popoverRef}
      tabIndex={-1}
      role="dialog"
      aria-label={NT.bellLabel}
      data-testid="mf-nt-popover"
      className={styles.popover}
    >
      <div className={styles.header}>
        <span className={styles.headerTitle}>{NT.bellLabel}</span>
        {hasUnread && (
          <button
            type="button"
            data-testid="mf-nt-mark-all"
            data-clickable
            data-effect="mark-all-read"
            onClick={() => void onMarkAll()}
            className={styles.linkBtn}
          >
            {NT.markAll}
          </button>
        )}
      </div>

      {status === "loading" && (
        <div role="status" aria-label={NT.bellLabel}>
          {[0, 1, 2].map(idx => (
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
          {onRetry && (
            <button
              type="button"
              data-clickable
              data-effect="retry-notifications"
              onClick={onRetry}
              className={styles.linkBtn}
            >
              {NT.retry}
            </button>
          )}
        </div>
      )}

      {status === "ready" && items.length === 0 && (
        <div data-testid="mf-nt-empty" className={styles.stateBox}>
          <div className={styles.emptyTitle}>{NT.emptyTitle}</div>
          <div className={styles.emptySub}>{NT.caughtUp}</div>
        </div>
      )}

      {status === "ready" && items.length > 0 && (
        <div className={styles.list}>
          {items.map(item => (
            <NotificationRow
              key={item.id}
              item={item}
              variant="popover"
              onOpen={onOpen}
              now={now}
            />
          ))}
        </div>
      )}

      <div className={styles.footer}>
        <button
          type="button"
          data-testid="mf-nt-see-all"
          data-clickable
          data-effect="navigate-notifications"
          onClick={() => navigate(paths.notifications())}
          className={styles.linkBtn}
        >
          {NT.seeAll}
        </button>
        <button
          type="button"
          data-testid="mf-nt-settings"
          data-clickable
          data-effect="navigate-notification-settings"
          onClick={() => navigate("/profile/settings/notifications")}
          className={styles.linkBtn}
        >
          {NT.settings}
        </button>
      </div>
    </div>
  );
}
