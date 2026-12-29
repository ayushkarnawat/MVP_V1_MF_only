import { type CSSProperties, Fragment } from "react";
import type { Slider } from "./types";

export function SliderRows({ sliders, valueOf, onMove, staticMode, busy }: {
  sliders: Slider[];
  valueOf: (s: Slider) => string;
  onMove: (key: string, value: string) => void;
  staticMode?: boolean;
  busy?: boolean;
}) {
  return sliders.map(s => {
    const value = valueOf(s);
    const min = Number(s.min) || 0;
    const max = Number(s.max) || 100;
    const at = Number.isFinite(Number(value)) ? Number(value) : min;
    const pct = max > min ? Math.round(((at - min) / (max - min)) * 100) : 0;
    return (
      <Fragment key={s.key}>
        <div className="mira-amt">
          <span>{s.label}</span>
          <b>{s.shown}</b>
        </div>
        <input
          type="range"
          tabIndex={staticMode ? -1 : undefined}
          min={s.min}
          max={s.max}
          step={s.step}
          value={value}
          disabled={busy}
          aria-label={s.label}
          style={{ "--mira-f": `${pct}%`, "--f": `${pct}%` } as CSSProperties}
          onChange={e => onMove(s.key, e.target.value)}
        />
      </Fragment>
    );
  });
}
