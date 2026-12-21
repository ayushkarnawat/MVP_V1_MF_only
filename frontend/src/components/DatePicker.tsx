import { useEffect, useState } from "react";
import { Calendar, ChevronLeft, ChevronRight } from "lucide-react";

export interface DatePickerProps {
  id?: string;
  value: string;
  onChange: (nextIso: string) => void;
  required?: boolean;
  placeholder?: string;
  className?: string;
  ariaLabel?: string;
}

const MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

function formatDdMmYyyy(iso: string): string {
  const match = iso.trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!match) return "";
  return `${match[3]}/${match[2]}/${match[1]}`;
}

function initialViewMonth(value: string): { year: number; month: number } {
  const match = value.trim().match(/^(\d{4})-(\d{2})-/);
  if (match) {
    return { year: Number(match[1]), month: Number(match[2]) - 1 };
  }
  const now = new Date();
  return { year: now.getFullYear(), month: now.getMonth() };
}

export function DatePicker({
  id,
  value,
  onChange,
  required,
  placeholder = "Pick a date",
  className = "",
  ariaLabel,
}: DatePickerProps) {
  const [open, setOpen] = useState(false);
  const [view, setView] = useState(() => initialViewMonth(value));

  useEffect(() => {
    if (value) {
      setView(initialViewMonth(value));
    }
  }, [value]);

  const display = formatDdMmYyyy(value);
  const daysInMonth = new Date(view.year, view.month + 1, 0).getDate();
  const firstDayOfWeek = new Date(view.year, view.month, 1).getDay();

  const stepMonth = (delta: number) => {
    setView((prev) => {
      const next = new Date(prev.year, prev.month + delta, 1);
      return { year: next.getFullYear(), month: next.getMonth() };
    });
  };

  const selectDay = (day: number) => {
    const mm = String(view.month + 1).padStart(2, "0");
    const dd = String(day).padStart(2, "0");
    onChange(`${view.year}-${mm}-${dd}`);
    setOpen(false);
  };

  return (
    <div className="relative">
      <div className="relative flex items-center">
        <input
          id={id}
          type="text"
          readOnly
          value={display}
          placeholder={placeholder}
          aria-required={required}
          aria-label={ariaLabel}
          data-testid="qf-date-input"
          className={`${className} pr-9 cursor-pointer`}
          onClick={() => setOpen(true)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              setOpen((o) => !o);
            } else if (e.key === "Escape") {
              setOpen(false);
            }
          }}
        />
        <button
          type="button"
          aria-label="Open calendar"
          data-testid="qf-date-calendar-btn"
          onClick={() => setOpen((o) => !o)}
          className="absolute right-2 rounded p-1 text-[var(--ui-text-muted)] hover:text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]"
        >
          <Calendar className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      {open && (
        <div
          role="dialog"
          aria-label="Choose date"
          data-testid="qf-date-calendar"
          className="absolute left-0 z-30 mt-1.5 w-64 rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-3 shadow-[var(--shadow-md)]"
          onKeyDown={(e) => {
            if (e.key === "Escape") setOpen(false);
          }}
        >
          <div className="mb-2 flex items-center justify-between">
            <button
              type="button"
              aria-label="Previous month"
              onClick={() => stepMonth(-1)}
              className="rounded p-1 text-[var(--ui-text-muted)] hover:bg-[var(--ui-row-hover)] hover:text-[var(--ui-text)]"
            >
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
            </button>
            <span className="text-xs font-semibold text-[var(--ui-text)]">
              {MONTH_NAMES[view.month]} {view.year}
            </span>
            <button
              type="button"
              aria-label="Next month"
              onClick={() => stepMonth(1)}
              className="rounded p-1 text-[var(--ui-text-muted)] hover:bg-[var(--ui-row-hover)] hover:text-[var(--ui-text)]"
            >
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>

          <div className="grid grid-cols-7 gap-1 text-center text-[11px] text-[var(--ui-text-muted)]">
            {["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((d) => (
              <span key={d}>{d}</span>
            ))}
          </div>

          <div className="mt-1 grid grid-cols-7 gap-1">
            {Array.from({ length: firstDayOfWeek }).map((_, idx) => (
              <span key={`empty-${idx}`} />
            ))}
            {Array.from({ length: daysInMonth }, (_, i) => i + 1).map((day) => {
              const iso = `${view.year}-${String(view.month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
              const selected = value === iso;
              return (
                <button
                  key={day}
                  type="button"
                  aria-label={`${day} ${MONTH_NAMES[view.month]} ${view.year}`}
                  aria-pressed={selected}
                  onClick={() => selectDay(day)}
                  className={
                    "rounded py-1 text-xs tabular-nums focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)] " +
                    (selected
                      ? "bg-[var(--pos)] font-bold text-[var(--ui-on-green)]"
                      : "text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)]")
                  }
                >
                  {day}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
