import { useEffect, useRef, useState } from "react";
import { Bell } from "lucide-react";
import { useAppNavigate } from "../../shell/nav/useAppNavigate";
import { NotificationsPopover } from "./NotificationsPopover";
import { NT } from "./notificationsCopy";
import { useNotifications } from "./useNotifications";
import type { NotificationItem } from "./types";
import styles from "./notifications.module.css";

export function BellButton() {
  const [open, setOpen] = useState(false);
  const wrapperRef = useRef<HTMLDivElement>(null);
  const bellRef = useRef<HTMLButtonElement>(null);
  const navigate = useAppNavigate();
  const { items, unread, status, markRead, markAllRead, reload } = useNotifications({ limit: 4 });

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        bellRef.current?.focus();
      }
    };
    const onPress = (e: MouseEvent) => {
      if (!wrapperRef.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onPress);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onPress);
    };
  }, [open]);

  const handleOpenItem = async (item: NotificationItem) => {
    if (!item.read_at) {
      await markRead(item.id);
    }
    setOpen(false);
    if (item.link) {
      navigate(item.link);
    }
  };

  const handleNavigate = (path: string) => {
    setOpen(false);
    navigate(path);
  };

  const label = unread > 0 ? `${NT.bellLabel}, ${unread} unread` : NT.bellLabel;

  return (
    <div ref={wrapperRef} className={styles.bellWrap}>
      <button
        ref={bellRef}
        type="button"
        data-testid="mf-nt-bell"
        data-clickable
        data-effect="toggle-notifications-popover"
        aria-label={label}
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen(prev => !prev)}
        className={styles.bellBtn}
      >
        <Bell size={17} strokeWidth={2} aria-hidden="true" />
        {unread > 0 && (
          <span data-testid="mf-nt-bell-count" aria-hidden="true" className={styles.badge}>
            {unread > 9 ? NT.countCap : String(unread)}
          </span>
        )}
      </button>
      {open && (
        <NotificationsPopover
          items={items}
          status={status}
          onMarkAll={markAllRead}
          onOpen={handleOpenItem}
          onNavigate={handleNavigate}
          onRetry={reload}
        />
      )}
    </div>
  );
}
