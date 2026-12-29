import { type CSSProperties, Fragment, useEffect, useRef, useState } from "react";
import type { Point, Slider } from "../types";
import { Compare } from "./charts/Compare";
import { Line } from "./charts/Line";
import { Lots } from "./charts/Lots";
import { Split } from "./charts/Split";
import { Sure } from "./charts/Sure";
import { Waterfall } from "./charts/Waterfall";

export interface ChartBlockProps {
  chart: "waterfall" | "split" | "lots" | "compare" | "line" | "month" | "sure";
  points: Point[];
  plain: string;
  tabs?: { key: string; label: string; on: boolean }[];
  sliders?: Slider[];
  staticMode?: boolean;
  onTabChange?: (key: string) => void;
  onSliderChange?: (key: string, value: string) => void;
}

export function Chart({
  chart,
  points,
  plain,
  tabs,
  sliders,
  staticMode = false,
  onTabChange,
  onSliderChange,
}: ChartBlockProps) {
  const [sliderValues, setSliderValues] = useState<Record<string, string>>({});
  const timersRef = useRef<Record<string, ReturnType<typeof setTimeout>>>({});

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      Object.values(timers).forEach(clearTimeout);
    };
  }, []);

  const handleSliderInput = (s: Slider, nextValue: string) => {
    setSliderValues(prev => ({ ...prev, [s.key]: nextValue }));
    if (timersRef.current[s.key]) {
      clearTimeout(timersRef.current[s.key]);
    }
    timersRef.current[s.key] = setTimeout(() => {
      onSliderChange?.(s.key, nextValue);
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
              onClick={() => onTabChange?.(t.key)}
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
      {(chart === "line" || chart === "month") && <Line points={points} plain={plain} />}
      {chart === "sure" && <Sure points={points} plain={plain} />}
    </>
  );
}
