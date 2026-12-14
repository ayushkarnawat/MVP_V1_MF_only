import { useId, useRef, useState } from "react";
import type { KeyboardEvent, ReactNode } from "react";

export interface ComboboxProps<T> {
  items: readonly T[];
  onSelect: (item: T) => void;
  render: (item: T) => ReactNode;
  ariaLabel: string;
}

// Select-only combobox: DOM focus stays on the trigger while options are active.
export function Combobox<T>({ items, onSelect, render, ariaLabel }: ComboboxProps<T>) {
  const id = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [selection, setSelection] = useState<{ item: T } | null>(null);
  const activeIndex = items.length ? Math.min(active, items.length - 1) : -1;
  const expanded = open && items.length > 0;

  function select(index: number) {
    if (index < 0 || index >= items.length) return;
    setSelection({ item: items[index] });
    setOpen(false);
    trigger.current?.focus();
    onSelect(items[index]);
  }

  function onKeyDown(event: KeyboardEvent<HTMLButtonElement>) {
    const { key } = event;
    if (key === "Tab") { setOpen(false); return; }
    if (key === "Escape") { event.preventDefault(); setOpen(false); return; }
    if (!["ArrowDown", "ArrowUp", "Home", "End", "Enter", " "].includes(key)) return;
    event.preventDefault();
    if (!items.length) return;
    if (key === "Enter" || key === " ") {
      if (expanded) select(activeIndex);
      else { setActive(0); setOpen(true); }
      return;
    }
    setOpen(true);
    if (key === "Home") setActive(0);
    else if (key === "End") setActive(items.length - 1);
    else if (!expanded) setActive(key === "ArrowUp" ? items.length - 1 : 0);
    else setActive((activeIndex + (key === "ArrowDown" ? 1 : -1) + items.length) % items.length);
  }

  return (
    <div onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false); }} style={{ position: "relative", fontFamily: "var(--font-body)", fontSize: "var(--type-body-size)", color: "var(--ui-text)" }}>
      <button ref={trigger} type="button" role="combobox" aria-label={ariaLabel} aria-haspopup="listbox" aria-expanded={expanded} aria-controls={`${id}-list`} aria-activedescendant={expanded ? `${id}-${activeIndex}` : undefined} onKeyDown={onKeyDown} onClick={() => { setActive(0); setOpen(!expanded); }} className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]" style={{ padding: "var(--space-2) var(--space-3)", borderRadius: "var(--radius-sm)", backgroundColor: "var(--ui-card)", color: "var(--ui-text)", fontSize: "var(--type-body-size)" }}>
        {selection && items.includes(selection.item) ? render(selection.item) : ariaLabel}
      </button>
      {expanded && (
        <ul id={`${id}-list`} role="listbox" aria-label={ariaLabel} style={{ position: "absolute", listStyle: "none", margin: "var(--space-1)", padding: "var(--space-2)", background: "var(--ui-elevated)", borderRadius: "var(--radius-sm)", boxShadow: "var(--shadow-md)" }}>
          {items.map((item, index) => (
            <li key={`${id}-${index}`} id={`${id}-${index}`} role="option" aria-selected={selection !== null && Object.is(selection.item, item)} onMouseDown={event => event.preventDefault()} onMouseMove={() => setActive(index)} onClick={() => select(index)} style={{ padding: "var(--space-2) var(--space-3)", borderRadius: "var(--radius-sm)", background: index === activeIndex ? "var(--ui-row-hover)" : "var(--ui-elevated)", cursor: "pointer" }}>
              {render(item)}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
