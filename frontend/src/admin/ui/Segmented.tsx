import "./adminUi.css";

export interface SegmentedItem<T extends string = string> {
  value: T;
  label: string;
  disabled?: boolean;
}

export interface SegmentedProps<T extends string = string> {
  value: T;
  onChange: (value: T) => void;
  items: SegmentedItem<T>[];
  ariaLabel?: string;
  testId?: string;
}

export function Segmented<T extends string = string>({
  value,
  onChange,
  items,
  ariaLabel,
  testId,
}: SegmentedProps<T>) {
  return (
    <div
      role="tablist"
      aria-label={ariaLabel}
      className="ufa-seg"
      data-testid={testId}
    >
      {items.map((item) => {
        const selected = item.value === value;
        return (
          <button
            key={item.value}
            type="button"
            role="tab"
            aria-selected={selected}
            disabled={item.disabled}
            data-clickable=""
            data-effect="select-segment"
            className={`ufa-seg-btn${selected ? " is-on" : ""}`}
            onClick={() => {
              if (!item.disabled) onChange(item.value);
            }}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}
