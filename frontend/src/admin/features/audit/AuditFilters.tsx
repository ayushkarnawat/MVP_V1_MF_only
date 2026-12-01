import { useEffect, useRef, useState } from "react";
import type { AuditRow } from "../../lib/adminTypes";
import type { AuditFilter } from "./auditApi";
import { auditCopy } from "./auditCopy";

interface AuditFiltersProps {
  filter: AuditFilter;
  rows: AuditRow[];
  total: number | null;
  nowIso: string;
  onChange: (next: AuditFilter) => void;
}

type FilterKey = "person" | "module" | "range";

interface PickerOption {
  label: string;
  value: string;
}

const MODULE_OPTIONS: PickerOption[] = [
  { label: auditCopy.allModules, value: "" },
  { label: "Rules", value: "settings" },
  { label: "Data pipelines", value: "pipelines" },
  { label: "Users", value: "users" },
  { label: "Flags", value: "flags" },
  { label: "Sign-in", value: "signin" },
];

function pad2(n: number): string {
  return String(n).padStart(2, "0");
}

function istDayOffset(nowIso: string, daysBack: number): string {
  const istMs = Date.parse(nowIso) + 330 * 60_000 - daysBack * 86_400_000;
  const d = new Date(istMs);
  return `${d.getUTCFullYear()}-${pad2(d.getUTCMonth() + 1)}-${pad2(d.getUTCDate())}`;
}

function formatTotal(total: number): string {
  return `${String(total).replace(/\B(?=(\d{3})+(?!\d))/g, ",")} ${auditCopy.entries}`;
}

export function AuditFilters({ filter, rows, total, nowIso, onChange }: AuditFiltersProps) {
  const [openPicker, setOpenPicker] = useState<FilterKey | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRefs = useRef<Record<FilterKey, HTMLButtonElement | null>>({
    person: null,
    module: null,
    range: null,
  });

  useEffect(() => {
    if (!openPicker) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        const current = openPicker;
        setOpenPicker(null);
        triggerRefs.current[current]?.focus();
      }
    };
    const onMouseDown = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpenPicker(null);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("mousedown", onMouseDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("mousedown", onMouseDown);
    };
  }, [openPicker]);

  const seenPeople = new Set<string>();
  for (const row of rows) {
    if (row.who) seenPeople.add(row.who);
  }
  const personOptions: PickerOption[] = [
    { label: auditCopy.allPeople, value: "" },
    ...Array.from(seenPeople).map(person => ({ label: person, value: person })),
  ];

  const today = istDayOffset(nowIso, 0);
  const since30 = istDayOffset(nowIso, 29);
  const since7 = istDayOffset(nowIso, 6);

  const rangeOptions: PickerOption[] = [
    { label: auditCopy.last30Days, value: "30" },
    { label: auditCopy.NEW_last7Days, value: "7" },
  ];

  const personLabel = filter.person || auditCopy.allPeople;
  const moduleLabel = MODULE_OPTIONS.find(opt => opt.value === (filter.module ?? ""))?.label ?? filter.module ?? auditCopy.allModules;
  const rangeLabel = filter.since === since7 ? auditCopy.NEW_last7Days : auditCopy.last30Days;

  function selectOption(key: FilterKey, value: string) {
    const next: AuditFilter = { ...filter, cursor: undefined };
    if (key === "person") {
      next.person = value || undefined;
    } else if (key === "module") {
      next.module = value || undefined;
    } else {
      next.since = value === "7" ? since7 : since30;
      next.until = today;
    }
    setOpenPicker(null);
    onChange(next);
    triggerRefs.current[key]?.focus();
  }

  function renderChip(key: FilterKey, label: string, options: PickerOption[], selectedValue: string) {
    const isOpen = openPicker === key;
    return (
      <div className="mf-ad-audit-filter-wrap">
        <button
          type="button"
          data-clickable
          data-effect={`audit.filter.${key}`}
          data-testid="mf-ad-audit-filter"
          data-filter={key}
          aria-haspopup="listbox"
          aria-expanded={isOpen}
          className="mf-ad-audit-filter-btn"
          ref={el => {
            triggerRefs.current[key] = el;
          }}
          onClick={() => setOpenPicker(isOpen ? null : key)}
        >
          {label}
        </button>
        {isOpen && (
          <div role="listbox" aria-label={label} className="mf-ad-audit-popover">
            {options.map(opt => (
              <div
                key={opt.value || "__all"}
                role="option"
                tabIndex={0}
                aria-selected={opt.value === selectedValue}
                className="mf-ad-audit-option"
                onClick={() => selectOption(key, opt.value)}
                onKeyDown={e => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    selectOption(key, opt.value);
                  }
                }}
              >
                {opt.label}
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <div ref={containerRef} className="mf-ad-audit-filters">
      {renderChip("person", personLabel, personOptions, filter.person ?? "")}
      {renderChip("module", moduleLabel, MODULE_OPTIONS, filter.module ?? "")}
      {renderChip("range", rangeLabel, rangeOptions, filter.since === since7 ? "7" : "30")}
      {total !== null && (
        <span data-testid="mf-ad-audit-count" className="mf-ad-audit-count">
          {formatTotal(total)}
        </span>
      )}
    </div>
  );
}
