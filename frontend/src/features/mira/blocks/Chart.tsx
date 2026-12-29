import { type CSSProperties, Fragment, useEffect, useRef, useState } from "react";
import type { Point, Slider } from "../types";
import { Compare } from "./charts/Compare";
import { Line } from "./charts/Line";
import { Lots } from "./charts/Lots";
import { Split } from "./charts/Split";
import { Sure } from "./charts/Sure";
import { Waterfall } from "./charts/Waterfall";

/** What is chosen on a chart: the person, and every slider's value. */
export interface Again { memberKey?: string; sliders?: Record<string, string> }

export interface ChartBlockProps {
  chart: "waterfall" | "split" | "lots" | "compare" | "line" | "month" | "sure";
  points: Point[];
  plain: string;
  tabs?: { key: string; label: string; on: boolean }[];
  sliders?: Slider[];
  staticMode?: boolean;
  busy?: boolean;
  onAgain?: (again: Again) => void;
}

export function Chart({
  chart,
  points,
  plain,
  tabs,
  sliders,
  staticMode = false,
  busy = false,
  onAgain,
}: ChartBlockProps) {
  const [sliderValues, setSliderValues] = useState<Record<string, string>>({});
  const timersRef = useRef<Record<string, ReturnType<typeof setTimeout>>>({});

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      Object.values(timers).forEach(clearTimeout);
    };
  }, []);

  // A new answer brings its own values. Keep only what is still being moved.
  useEffect(() => {
    setSliderValues(moved => Object.fromEntries(Object.entries(moved).filter(([key]) => timersRef.current[key])));
  }, [sliders]);

  const again = (memberKey?: string, moved?: Record<string, string>): Again => ({
    memberKey: memberKey ?? tabs?.find(t => t.on)?.key,
    sliders: sliders?.length ? Object.fromEntries(sliders.map(s => [s.key, moved?.[s.key] ?? sliderValues[s.key] ?? s.value])) : undefined,
  });

  const handleSliderInput = (s: Slider, nextValue: string) => {
    setSliderValues(prev => ({ ...prev, [s.key]: nextValue }));
    if (timersRef.current[s.key]) {
      clearTimeout(timersRef.current[s.key]);
    }
    timersRef.current[s.key] = setTimeout(() => {
      delete timersRef.current[s.key];
      onAgain?.(again(undefined, { [s.key]: nextValue }));
    }, 300);
  };

  return (
    <>
      {tabs && tabs.length > 0 && (
        <div className="mira-seg">
          {tabs.map(t => (
            <button
              key={t.key}
              type="button"
              tabIndex={staticMode ? -1 : undefined}
              aria-pressed={t.on}
              disabled={busy}
              onClick={() => onAgain?.(again(t.key))}
            >
              {t.label}
            </button>
          ))}
        </div>
      )}
      {sliders &&
        sliders.map(s => {
          const val = sliderValues[s.key] ?? s.value;
          const minN = Number(s.min) || 0;
          const maxN = Number(s.max) || 100;
          const curN = Number(val) || minN;
          const pct = maxN > minN ? Math.round(((curN - minN) / (maxN - minN)) * 100) : 0;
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
                value={val}
                disabled={busy}
                aria-label={s.label}
                style={{ "--mira-f": `${pct}%`, "--f": `${pct}%` } as CSSProperties}
                onChange={e => handleSliderInput(s, e.target.value)}
              />
            </Fragment>
          );
        })}
      {chart === "waterfall" && <Waterfall points={points} plain={plain} />}
      {chart === "split" && <Split points={points} plain={plain} />}
      {chart === "lots" && <Lots points={points} plain={plain} />}
      {chart === "compare" && <Compare points={points} plain={plain} />}
      {chart === "line" && points.length === 2 && points[0].y === "range" ? (
        <div className="mira-rg">
          <span>{points[0].x}</span>
          <i>
            <u />
          </i>
          <span>{points[1].x}</span>
        </div>
      ) : (
        (chart === "line" || chart === "month") && <Line points={points} plain={plain} />
      )}
      {chart === "sure" && <Sure points={points} plain={plain} />}
    </>
  );
}
