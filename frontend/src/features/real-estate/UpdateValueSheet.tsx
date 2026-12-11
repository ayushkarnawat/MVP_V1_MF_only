import { useEffect, useId, useState } from "react";
import { Modal } from "../../components/Modal";
import { formatCompactRupees, formatDate } from "../../lib/format";
import type { UpdateValueSheetProps } from "./PropertyValuationTab.props";
import { realEstateValuationCopy as copy } from "./realEstateValuationCopy";

// TODO(Claude): backend PropertyValueIn.source has no "other" value
export const OTHER_SOURCE = "manual_override";

const CHIP_TO_SOURCE: Record<(typeof copy.sheet.chips)[number], string> = {
  "Self-estimated": "self",
  "Broker estimate": "broker",
  "Valuation report": "valuation_report",
  "Ready Reckoner": "ready_reckoner",
  "Index estimate": "index_estimate_accepted",
  Other: OTHER_SOURCE,
};

export function UpdateValueSheet({
  open,
  initialValue,
  estimate,
  onSave,
  onCancel,
}: UpdateValueSheetProps) {
  const valueId = useId();
  const dateId = useId();
  const noteId = useId();

  const [value, setValue] = useState(initialValue.value);
  const [asOf, setAsOf] = useState(initialValue.as_of);
  const [source, setSource] = useState<string | null>(initialValue.source);
  const [note, setNote] = useState(initialValue.note ?? "");

  useEffect(() => {
    if (open) {
      setValue(initialValue.value);
      setAsOf(initialValue.as_of);
      setSource(initialValue.source);
      setNote(initialValue.note ?? "");
    }
  }, [open, initialValue]);

  const handleUseEstimate = () => {
    if (!estimate) return;
    setValue(estimate.value);
    setSource("index_estimate_accepted");
  };

  const handleSave = () => {
    if (!source) return;
    onSave({
      value,
      as_of: asOf,
      source,
      note: note.trim() === "" ? null : note,
    });
  };

  return (
    <Modal variant="sheet" title={copy.sheet.title} isOpen={open} onClose={onCancel}>
      <div className="space-y-3">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label
              htmlFor={valueId}
              className="block font-body text-xs font-semibold text-[var(--ui-text)]"
            >
              {copy.sheet.value}
            </label>
            <div className="mt-1 flex items-center rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 focus-within:border-[var(--ui-focus)]">
              <span aria-hidden="true" className="mr-1.5 font-body text-sm text-[var(--ui-text-muted)]">
                ₹
              </span>
              <input
                id={valueId}
                type="text"
                inputMode="decimal"
                value={value}
                onChange={(e) => setValue(e.target.value)}
                className="w-full bg-transparent font-body text-sm text-[var(--ui-text)] outline-none"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor={dateId}
              className="block font-body text-xs font-semibold text-[var(--ui-text)]"
            >
              {copy.sheet.date}
            </label>
            <div className="relative mt-1 flex items-center rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 focus-within:border-[var(--ui-focus)]">
              <span aria-hidden="true" className="font-body text-sm text-[var(--ui-text)]">
                {formatDate(asOf)}
              </span>
              <input
                id={dateId}
                type="date"
                value={asOf}
                onChange={(e) => setAsOf(e.target.value)}
                className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
              />
            </div>
          </div>
        </div>

        <div>
          <div className="font-body text-xs font-semibold text-[var(--ui-text)]">
            {copy.sheet.source}
          </div>
          <div className="mt-1.5 flex flex-wrap gap-2">
            {copy.sheet.chips.map((chipLabel) => {
              const chipSource = CHIP_TO_SOURCE[chipLabel];
              const pressed = source === chipSource;
              return (
                <button
                  key={chipLabel}
                  type="button"
                  aria-pressed={pressed}
                  onClick={() => setSource(chipSource)}
                  className={
                    "rounded-full border px-3 py-1 font-body text-xs font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] " +
                    (pressed
                      ? "border-[var(--pos)] bg-[var(--pos-bg)] text-[var(--pos-text)]"
                      : "border-[var(--ui-border)] bg-[var(--ui-elevated)] text-[var(--ui-text)] hover:border-[var(--ui-border-hover)]")
                  }
                >
                  {chipLabel}
                </button>
              );
            })}
          </div>
        </div>

        <div>
          <label
            htmlFor={noteId}
            className="block font-body text-xs font-semibold text-[var(--ui-text)]"
          >
            {copy.sheet.note}
          </label>
          <input
            id={noteId}
            type="text"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder={copy.sheet.notePlaceholder}
            className="mt-1 w-full rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 font-body text-sm text-[var(--ui-text)] placeholder:text-[var(--ui-text-muted)] outline-none focus:border-[var(--ui-focus)]"
          />
        </div>

        {estimate !== null && (
          <div className="flex items-center justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--info-border)] bg-[var(--info-bg)] px-3 py-2.5 text-sm text-[var(--info-text)]">
            <span className="font-body text-xs">
              {copy.sheet.suggests.replace("{label}", estimate.source_label)}{" "}
              <strong className="font-semibold">{formatCompactRupees(estimate.value)}</strong>{" "}
              <span className="inline-flex items-center rounded-full border border-[var(--info-border)] px-2 py-0.5 text-[11px] font-semibold">
                {copy.sheet.illustrative}
              </span>
              . {copy.sheet.suggestTail}
            </span>
            <button
              type="button"
              onClick={handleUseEstimate}
              className="shrink-0 font-heading text-xs font-semibold text-[var(--info-text)] underline-offset-2 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {copy.sheet.use}
            </button>
          </div>
        )}

        <div className="flex justify-end gap-2 pt-1">
          <button
            type="button"
            onClick={onCancel}
            className="inline-flex items-center justify-center rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-4 py-2 font-heading text-sm font-semibold text-[var(--ui-text)] hover:border-[var(--ui-border-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {copy.sheet.cancel}
          </button>
          <button
            type="button"
            disabled={!source}
            onClick={handleSave}
            className="inline-flex items-center justify-center rounded-[var(--radius-md)] bg-[var(--pos)] px-4 py-2 font-heading text-sm font-semibold text-[var(--ui-on-green)] shadow-[var(--shadow-sm)] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          >
            {copy.sheet.save}
          </button>
        </div>
      </div>
    </Modal>
  );
}
