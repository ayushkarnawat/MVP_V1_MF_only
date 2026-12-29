import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { MIRA_COPY } from "../copy";
import { useMira } from "../MiraProvider";
import { pickRange, type PickSeries } from "./pick";
import { RangeHandles } from "./RangeHandles";

export interface CircleLayerSeries {
  key: string;
  name?: string;
  color?: string;
  values?: (number | null)[];
  points?: { x: number; y: number; at: string }[];
}

export interface CircleLayerProps {
  chart: string;
  series: CircleLayerSeries[];
  toX: (index: number) => number;
  toY: (value: number) => number;
  width: number;
  height: number;
  dates?: string[];
  top?: number;
  bottom?: number;
  onRange?: (result: { series: string; from: string; to: string }) => void;
}

export function CircleLayer({
  chart,
  series,
  toX,
  toY,
  width,
  height,
  dates,
  top = 12,
  bottom = 24,
  onRange,
}: CircleLayerProps) {
  const { status, openMira } = useMira();
  const lang = status?.language ?? "en";
  const copy = MIRA_COPY[lang];

  const [active, setActive] = useState(false);
  const [shape, setShape] = useState<[number, number][]>([]);
  const [drawing, setDrawing] = useState(false);
  const [tapStart, setTapStart] = useState<{ seriesKey: string; index: number } | null>(null);
  const [selected, setSelected] = useState<{ seriesKey: string; fromIndex: number; toIndex: number } | null>(null);
  const [ambiguous, setAmbiguous] = useState<string[] | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const svgRef = useRef<SVGSVGElement | null>(null);
  const longPressTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const touchOrigin = useRef<{ x: number; y: number } | null>(null);

  const resolvedSeries = useMemo<(PickSeries & { name: string; color: string })[]>(() => {
    return series.map(s => {
      if (s.points && s.points.length > 0) {
        return {
          key: s.key,
          name: s.name ?? s.key,
          color: s.color ?? "#16A34A",
          points: s.points,
        };
      }
      const vals = s.values ?? [];
      const pts: { x: number; y: number; at: string }[] = [];
      vals.forEach((v, idx) => {
        if (v === null || !Number.isFinite(v)) return;
        pts.push({
          x: toX(idx),
          y: toY(v),
          at: dates?.[idx] ?? String(idx),
        });
      });
      return {
        key: s.key,
        name: s.name ?? s.key,
        color: s.color ?? "#16A34A",
        points: pts,
      };
    });
  }, [series, toX, toY, dates]);

  const toSvgCoords = useCallback(
    (clientX: number, clientY: number): [number, number] => {
      const el = svgRef.current;
      if (!el) return [0, 0];
      const rect = el.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return [0, 0];
      return [((clientX - rect.left) / rect.width) * width, ((clientY - rect.top) / rect.height) * height];
    },
    [width, height],
  );

  const commitRange = useCallback(
    (seriesKey: string, fromIndex: number, toIndex: number) => {
      const found = resolvedSeries.find(s => s.key === seriesKey);
      if (!found || found.points.length === 0) return;
      const lo = Math.max(0, Math.min(fromIndex, toIndex, found.points.length - 1));
      const hi = Math.max(0, Math.min(Math.max(fromIndex, toIndex), found.points.length - 1));
      const from = found.points[lo].at;
      const to = found.points[hi].at;
      setSelected({ seriesKey, fromIndex: lo, toIndex: hi });
      setAmbiguous(null);
      setMessage(null);
      onRange?.({ series: seriesKey, from, to });
      openMira({
        ask: `${from} to ${to}`,
        page: { card: chart, period: `${from}..${to}` },
      });
    },
    [resolvedSeries, onRange, openMira, chart],
  );

  const finishShape = useCallback(
    (pts: [number, number][]) => {
      if (pts.length < 4) {
        // Treat as a tap: pick nearest point on the first series.
        const target = resolvedSeries[0];
        if (!target || target.points.length === 0) return;
        const [px] = pts[0] ?? [0, 0];
        let bestIdx = 0;
        let bestDist = Infinity;
        target.points.forEach((pt, idx) => {
          const d = Math.abs(pt.x - px);
          if (d < bestDist) {
            bestDist = d;
            bestIdx = idx;
          }
        });
        if (!tapStart) {
          setTapStart({ seriesKey: target.key, index: bestIdx });
          setMessage(null);
        } else {
          const startIdx = tapStart.index;
          setTapStart(null);
          commitRange(target.key, Math.min(startIdx, bestIdx), Math.max(startIdx, bestIdx));
        }
        return;
      }

      const result = pickRange(pts, resolvedSeries);
      if ("ask" in result) {
        if (result.ask.length === 0) {
          setSelected(null);
          setAmbiguous(null);
          setMessage(copy.circleOutside);
        } else {
          setAmbiguous(result.ask);
          setMessage(copy.circleWhichLine);
        }
        return;
      }

      const s = resolvedSeries.find(item => item.key === result.series);
      if (!s) return;
      const fromIndex = Math.max(0, s.points.findIndex(p => p.at === result.from));
      const toIndex = Math.max(fromIndex, s.points.findIndex(p => p.at === result.to));
      commitRange(result.series, fromIndex, toIndex);
    },
    [resolvedSeries, tapStart, commitRange, copy.circleOutside, copy.circleWhichLine],
  );

  const handlePointerDown = (e: PointerEvent<SVGSVGElement>) => {
    if (!active) return;
    e.preventDefault();
    const pt = toSvgCoords(e.clientX, e.clientY);
    setDrawing(true);
    setShape([pt]);
    try {
      e.currentTarget.setPointerCapture(e.pointerId);
    } catch {
      // Ignore in test environments without pointer capture.
    }
  };

  const handlePointerMove = (e: PointerEvent<SVGSVGElement>) => {
    if (!active || !drawing) return;
    const pt = toSvgCoords(e.clientX, e.clientY);
    setShape(prev => [...prev, pt]);
  };

  const handlePointerUp = () => {
    if (!active || !drawing) return;
    setDrawing(false);
    finishShape(shape);
  };

  const handleContainerKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (!active && (e.key === "c" || e.key === "C")) {
      e.preventDefault();
      setActive(true);
      const primary = resolvedSeries[0];
      if (primary && primary.points.length >= 2) {
        const mid = Math.floor(primary.points.length / 2);
        setSelected({
          seriesKey: primary.key,
          fromIndex: Math.max(0, mid - 1),
          toIndex: Math.min(primary.points.length - 1, mid + 1),
        });
      }
      return;
    }

    if (!active) return;

    if (e.key === "Escape") {
      e.preventDefault();
      setActive(false);
      setShape([]);
      setSelected(null);
      setAmbiguous(null);
      setMessage(null);
      return;
    }

    const primary = resolvedSeries.find(s => s.key === selected?.seriesKey) ?? resolvedSeries[0];
    if (!primary || primary.points.length === 0) return;

    const curFrom = selected?.fromIndex ?? 0;
    const curTo = selected?.toIndex ?? Math.min(primary.points.length - 1, 1);

    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      const delta = e.key === "ArrowLeft" ? -1 : 1;
      if (e.shiftKey) {
        const nextTo = Math.max(curFrom, Math.min(primary.points.length - 1, curTo + delta));
        setSelected({ seriesKey: primary.key, fromIndex: curFrom, toIndex: nextTo });
      } else {
        const span = curTo - curFrom;
        const nextFrom = Math.max(0, Math.min(primary.points.length - 1 - span, curFrom + delta));
        setSelected({ seriesKey: primary.key, fromIndex: nextFrom, toIndex: nextFrom + span });
      }
    } else if (e.key === "Enter" && selected) {
      e.preventDefault();
      commitRange(primary.key, curFrom, curTo);
    }
  };

  // Long press on touch wakes the layer without blocking normal scroll when asleep.
  useEffect(() => {
    const parent = svgRef.current?.parentElement ?? null;
    if (!parent || active) return;

    const onTouchStart = (e: globalThis.PointerEvent) => {
      if (e.pointerType !== "touch") return;
      touchOrigin.current = { x: e.clientX, y: e.clientY };
      longPressTimer.current = setTimeout(() => {
        setActive(true);
      }, 450);
    };
    const onTouchMove = (e: globalThis.PointerEvent) => {
      if (!touchOrigin.current || !longPressTimer.current) return;
      if (
        Math.abs(e.clientX - touchOrigin.current.x) > 8 ||
        Math.abs(e.clientY - touchOrigin.current.y) > 8
      ) {
        clearTimeout(longPressTimer.current);
        longPressTimer.current = null;
      }
    };
    const onTouchEnd = () => {
      if (longPressTimer.current) {
        clearTimeout(longPressTimer.current);
        longPressTimer.current = null;
      }
      touchOrigin.current = null;
    };

    parent.addEventListener("pointerdown", onTouchStart);
    parent.addEventListener("pointermove", onTouchMove);
    parent.addEventListener("pointerup", onTouchEnd);
    parent.addEventListener("pointercancel", onTouchEnd);
    return () => {
      parent.removeEventListener("pointerdown", onTouchStart);
      parent.removeEventListener("pointermove", onTouchMove);
      parent.removeEventListener("pointerup", onTouchEnd);
      parent.removeEventListener("pointercancel", onTouchEnd);
    };
  }, [active]);

  if (!status?.enabled) return null;

  const activeSeries = selected ? resolvedSeries.find(s => s.key === selected.seriesKey) : null;
  const pathD =
    shape.length > 1 ? `M${shape.map(p => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join("L")}` : "";

  return (
    <div
      data-mira-circle={chart}
      tabIndex={0}
      onKeyDown={handleContainerKeyDown}
      style={{ position: "static" }}
    >
      <button
        className="mira-pl"
        type="button"
        aria-pressed={active}
        onClick={() => {
          setActive(prev => !prev);
          setMessage(null);
          setAmbiguous(null);
        }}
        style={{ position: "absolute", right: 22, top: 20, font: "600 13.5px/1.3 var(--mira-b)" }}
      >
        <svg
          viewBox="0 0 24 24"
          width="15"
          height="15"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          aria-hidden="true"
          style={{ verticalAlign: -2, marginRight: 7 }}
        >
          <ellipse cx="12" cy="12" rx="9" ry="7" strokeDasharray="40 9" transform="rotate(-18 12 12)" />
        </svg>
        {copy.circleToAsk}
      </button>

      {active && (
        <svg
          ref={svgRef}
          data-testid="mira-circle-overlay"
          viewBox={`0 0 ${width} ${height}`}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            touchAction: "none",
            cursor: "crosshair",
            zIndex: 3,
          }}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
        >
          {activeSeries && selected && (
            <RangeHandles
              points={activeSeries.points}
              fromIndex={selected.fromIndex}
              toIndex={selected.toIndex}
              top={top}
              plotHeight={Math.max(0, height - top - bottom)}
              color={activeSeries.color}
              onChange={(fromIdx, toIdx) => commitRange(activeSeries.key, fromIdx, toIdx)}
            />
          )}
          {pathD && (
            <path
              id="mira-czl"
              fill="rgba(34,197,94,.14)"
              stroke="#22C55E"
              strokeWidth="3.5"
              strokeLinecap="round"
              d={pathD}
            />
          )}
        </svg>
      )}

      {active && ambiguous && ambiguous.length > 1 && (
        <div className="mira-bt" role="group" aria-label={copy.circleWhichLine}>
          {ambiguous.map(key => {
            const s = resolvedSeries.find(item => item.key === key);
            return (
              <button
                key={key}
                type="button"
                onClick={() => {
                  const range = pickRange(shape, s ? [s] : []);
                  if ("series" in range && s) {
                    const fromIdx = Math.max(0, s.points.findIndex(p => p.at === range.from));
                    const toIdx = Math.max(fromIdx, s.points.findIndex(p => p.at === range.to));
                    commitRange(key, fromIdx, toIdx);
                  }
                }}
              >
                {s?.name ?? key}
              </button>
            );
          })}
        </div>
      )}

      <div aria-live="polite" className="mira-vh">
        {message ?? ""}
      </div>
    </div>
  );
}
