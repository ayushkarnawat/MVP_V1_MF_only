import type { Point, Slider } from "../types";
import { TwoLines } from "../charts/TwoLines";
import { SliderRows } from "../SliderRows";
import { useSliders } from "../useSliders";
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
  const tabOn = tabs?.find(t => t.on)?.key;
  const { valueOf, values, move } = useSliders(sliders, next => onAgain?.({ memberKey: tabOn, sliders: next }));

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
              onClick={() => onAgain?.({ memberKey: t.key, sliders: sliders?.length ? values() : undefined })}
            >
              {t.label}
            </button>
          ))}
        </div>
      )}
      {sliders && <SliderRows sliders={sliders} valueOf={valueOf} onMove={move} staticMode={staticMode} busy={busy} />}
      {chart === "waterfall" && <Waterfall points={points} plain={plain} />}
      {chart === "split" && <Split points={points} plain={plain} />}
      {chart === "lots" && <Lots points={points} plain={plain} />}
      {chart === "compare" && <Compare points={points} plain={plain} />}
      {chart === "line" && points.some(p => p.y2 !== undefined) ? (
        <TwoLines points={points} plain={plain} />
      ) : chart === "line" && points.length === 2 && points[0].y === "range" ? (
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
