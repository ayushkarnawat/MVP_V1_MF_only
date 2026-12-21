import {
  Bell,
  Calendar,
  ChartBar,
  Clock,
  Download,
  FileText,
  HardDrive,
  Info,
  Mail,
  Pencil,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";
import { formatNotificationTime } from "./timeLabel";
import type { NotificationItem } from "./types";
import styles from "./notifications.module.css";

const KIND_ICONS = {
  monthly_reminder: Bell,
  no_statement_member: Bell,
  import_needs_you: TriangleAlert,
  report_ready: FileText,
  journal_review_due: Pencil,
  statement_imported: Download,
  cas_forwarded: Mail,
  registrar_request_update: Clock,
  folio_health_change: ShieldCheck,
  tax_lot_turning_long_term: Calendar,
  xray_changes: ChartBar,
  vault_storage_full: HardDrive,
  product_notice: Info,
} as const;

export interface NotificationRowProps {
  item: NotificationItem;
  variant: "popover" | "page";
  onOpen?: (item: NotificationItem) => void | Promise<void>;
  now?: Date;
}

export function NotificationRow({ item, variant, onOpen, now }: NotificationRowProps) {
  const Icon = KIND_ICONS[item.kind as keyof typeof KIND_ICONS] ?? Bell;
  const isUnread = item.read_at === null;
  const testId = variant === "page" ? "mf-nt-page-item" : "mf-nt-item";

  return (
    <button
      type="button"
      data-testid={testId}
      data-clickable
      data-effect="open-notification"
      onClick={() => void onOpen?.(item)}
      className={styles.rowBtn}
    >
      <span className={styles.iconTile} aria-hidden="true">
        <Icon size={15} strokeWidth={2} />
      </span>
      <div className={styles.middle}>
        <div
          data-unread={isUnread ? "true" : "false"}
          className={isUnread ? `font-bold ${styles.titleUnread}` : styles.titleRead}
        >
          {item.title}
        </div>
        <div className={styles.body}>{item.body}</div>
      </div>
      <div className={styles.rightCol}>
        <div className={styles.time}>{formatNotificationTime(item.created_at, now ?? new Date())}</div>
        {isUnread && (
          <span
            data-testid="mf-nt-item-unread-dot"
            aria-hidden="true"
            className={styles.unreadDot}
          />
        )}
      </div>
    </button>
  );
}
