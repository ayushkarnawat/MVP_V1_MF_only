import { Button } from "../../components/Button";
import { formatCompactRupees } from "../../lib/format";
import { StatusChip } from "../assets-shared/StatusChip";
import { realEstateRrReminderCopy as copy } from "./realEstateRrReminderCopy";

export interface PropertyReminderData {
  property_name: string;
  value_used: string;
  typed_value: string;
  net_value: string;
  source_label: string;
  message: string;
}

export interface PropertyReminderCardProps {
  data: PropertyReminderData;
  onUpdateValue: () => void;
  onKeep: () => void;
  onSnooze: (months: number) => void;
}

export function PropertyReminderCard({
  data,
  onUpdateValue,
  onKeep,
  onSnooze,
}: PropertyReminderCardProps) {
  return (
    <section className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-4">
      <h6 className="mb-3 flex flex-wrap items-center gap-2 font-heading text-sm font-semibold text-[var(--ui-text)]">
        <span>{data.property_name}</span>
        <StatusChip kind="estimated" />
      </h6>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-3">
          <div className="text-xs text-[var(--ui-text-muted)]">{copy.reminder.valueUsed}</div>
          <div
            data-testid="re-reminder-value"
            className="mt-1 font-heading text-lg font-semibold text-[var(--ui-text)]"
          >
            {formatCompactRupees(data.value_used)}
          </div>
          <div className="mt-1 text-xs text-[var(--ui-text-muted)]">{data.source_label}</div>
        </div>

        <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-3">
          <div className="text-xs text-[var(--ui-text-muted)]">{copy.reminder.lastValue}</div>
          <div
            data-testid="re-reminder-typed-value"
            className="mt-1 font-heading text-lg font-semibold text-[var(--ui-text)]"
          >
            {formatCompactRupees(data.typed_value)}
          </div>
        </div>

        <div className="rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-3">
          <div className="text-xs text-[var(--ui-text-muted)]">{copy.reminder.netValue}</div>
          <div
            data-testid="re-reminder-net-value"
            className="mt-1 font-heading text-lg font-semibold text-[var(--ui-text)]"
          >
            {formatCompactRupees(data.net_value)}
          </div>
        </div>
      </div>

      <div className="mt-3 flex items-start gap-2 rounded-[var(--radius-md)] border border-[var(--warn-border)] bg-[var(--warn-bg)] px-3 py-2.5 text-xs text-[var(--warn-text)]">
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
          className="mt-0.5 shrink-0"
        >
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5M12 8h.01" />
        </svg>
        <span data-testid="re-reminder-message">
          {(() => {
            const dot = data.message.indexOf(". ");
            if (dot === -1) return data.message;
            return (
              <>
                <b>{data.message.slice(0, dot + 1)}</b>
                {data.message.slice(dot + 1)}
              </>
            );
          })()}
        </span>
      </div>

      <div className="mt-2.5 flex flex-wrap gap-2">
        <Button variant="primary" size="sm" type="button" onClick={onUpdateValue}>
          {copy.reminder.update}
        </Button>
        <Button variant="secondary" size="sm" type="button" onClick={onKeep}>
          {copy.reminder.keep}
        </Button>
        <Button variant="secondary" size="sm" type="button" onClick={() => onSnooze(3)}>
          {copy.reminder.snooze}
        </Button>
      </div>
    </section>
  );
}
