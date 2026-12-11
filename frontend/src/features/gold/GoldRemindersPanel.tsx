import { formatDate } from "../../lib/format";
import { goldPastCopy } from "./goldPastCopy";
import type { GoldReminder, GoldRemindersResponse } from "./types";

export interface GoldRemindMePayload {
  holding_id: string;
  kind: string;
  date: string;
}

export interface GoldRemindersPanelProps {
  data: Omit<GoldRemindersResponse, "reminders"> & {
    reminders: Array<Omit<GoldReminder, "kind"> & { kind: string }>;
  };
  onRemindMe: (payload: GoldRemindMePayload) => void;
}

function badgeToneForKind(kind: string): string {
  if (kind === "sgb_early_exit") {
    return "bg-[var(--warn-bg)] text-[var(--warn-text)]";
  }
  if (kind === "sgb_maturity") {
    return "border border-[var(--info-border)] bg-[var(--info-bg)] text-[var(--ui-text)]";
  }
  return "border border-[var(--ui-border)] bg-[var(--ui-card)] text-[var(--ui-text)]";
}

export function GoldRemindersPanel({ data, onRemindMe }: GoldRemindersPanelProps) {
  if (data.reminders.length === 0) {
    return null;
  }

  return (
    <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-[var(--space-4)]">
      <div className="mb-[var(--space-3)] flex items-center justify-between gap-[var(--space-2)]">
        <h6 className="font-heading text-sm font-bold text-[var(--ui-text)]">
          {goldPastCopy.reminders.title}
        </h6>
        <span className="text-xs text-[var(--ui-text-muted)]">
          {goldPastCopy.reminders.hint}
        </span>
      </div>
      <table className="w-full border-collapse text-left">
        <tbody>
          {data.reminders.map((reminder) => {
            const messageId = `gd-reminders-${reminder.kind}-msg`;
            return (
              <tr
                key={`${reminder.kind}-${reminder.date}`}
                data-testid={`gd-reminders-${reminder.kind}`}
                className="border-b border-[var(--ui-divider)] last:border-b-0"
              >
                <td className="py-[var(--space-3)] pr-[var(--space-3)] align-middle">
                  <span
                    className={
                      "inline-flex items-center whitespace-nowrap rounded-full px-[var(--space-2)] py-[var(--space-1)] font-heading text-xs font-bold " +
                      badgeToneForKind(reminder.kind)
                    }
                  >
                    {formatDate(reminder.date)}
                  </span>
                </td>
                <td className="px-[var(--space-3)] py-[var(--space-3)] align-middle">
                  <b id={messageId} className="font-bold text-[var(--ui-text)]">
                    {reminder.message}
                  </b>
                </td>
                <td className="py-[var(--space-3)] pl-[var(--space-3)] text-right align-middle">
                  {reminder.opt_in_required ? (
                    <button
                      type="button"
                      aria-describedby={messageId}
                      onClick={() =>
                        onRemindMe({
                          holding_id: data.holding_id,
                          kind: reminder.kind,
                          date: reminder.date,
                        })
                      }
                      className="inline-flex items-center whitespace-nowrap rounded-full border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-3)] py-[var(--space-1)] text-xs font-semibold text-[var(--ui-text)] transition-colors hover:border-[var(--ui-border-hover)] hover:bg-[var(--ui-row-hover)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ui-focus)] focus-visible:ring-offset-2 motion-reduce:transition-none"
                    >
                      {goldPastCopy.reminders.remindMe}
                    </button>
                  ) : null}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
