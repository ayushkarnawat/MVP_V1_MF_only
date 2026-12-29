import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent } from "react";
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
  period?: string;
  scheme_id?: string;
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
  period = "1Y",
  scheme_id,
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
  const { status, openMira, circleRange, setCircleRange, registerCircleChart } = useMira();
  const lang = status?.language ?? "en";
  const copy = MIRA_COPY[lang];

  const [active, setActive] = useState(false);
  const [shape, setShape] = useState<[number, number][]>([]);
  const [drawing, setDrawing] = useState(false);
  const [tapStart, setTapStart] = useState<{ seriesKey: string; index: number } | null>(null);
  const [selected, setSelected] = useState<{ seriesKey: string; fromIndex: number; toIndex: number } | null>(null);
  const [ambiguous, setAmbiguous] = useState<string[] | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const buttonRef = useRef<HTMLButtonElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const longPressTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const touchOrigin = useRef<{ x: number; y: number } | null>(null);
  const handleTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pendingHandleRef = useRef<{ seriesKey: string; fromIndex: number; toIndex: number } | null>(null);
  const activeRef = useRef(active);
  activeRef.current = active;
  /** The range the drawn circle stands for. When the range moves, the drawing no longer fits it. */
  const drawnRef = useRef<string | null>(null);

  const hasDates = (dates !== undefined && dates.length > 0) || series.some(s => (s.points?.length ?? 0) > 0);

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

  const resolvedDates = useMemo(
    () => (dates && dates.length > 0 ? dates : (resolvedSeries[0]?.points.map(p => p.at) ?? [])),
    [dates, resolvedSeries],
  );

  const marked = circleRange?.chart === chart;
  useEffect(() => {
    if (!circleRange || circleRange.chart !== chart) {
      setSelected(null);
      setShape([]);
      return;
    }
    const { series: seriesKey, fromIndex, toIndex } = circleRange;
    setSelected({ seriesKey, fromIndex, toIndex });
    if (drawnRef.current !== `${seriesKey}:${fromIndex}:${toIndex}`) setShape([]);
  }, [circleRange, chart]);

  // A first tap counts only while the layer is awake.
  useEffect(() => { if (!active) setTapStart(null); }, [active]);

  const selectMiddle = useCallback(() => {
    const primary = resolvedSeries[0];
    if (!primary || primary.points.length < 2) return;
    const mid = Math.floor(primary.points.length / 2);
    setSelected({
      seriesKey: primary.key,
      fromIndex: Math.max(0, mid - 1),
      toIndex: Math.min(primary.points.length - 1, mid + 1),
    });
  }, [resolvedSeries]);

  useEffect(() => {
    if (!status?.enabled || !hasDates || !registerCircleChart) return;
    registerCircleChart({
      chart,
      period,
      schemeId: scheme_id,
      dates: resolvedDates,
      series: resolvedSeries,
      onSelectRange: (seriesKey, fromIndex, toIndex) => {
        setSelected({ seriesKey, fromIndex, toIndex });
      },
    });
    return () => registerCircleChart(null);
  }, [status?.enabled, hasDates, registerCircleChart, chart, period, scheme_id, resolvedDates, resolvedSeries]);

  useEffect(() => () => {
    if (handleTimerRef.current) clearTimeout(handleTimerRef.current);
  }, []);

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
    (seriesKey: string, fromIndex: number, toIndex: number, replace = false) => {
      const found = resolvedSeries.find(s => s.key === seriesKey);
      if (!found || found.points.length === 0) return;
      const lo = Math.max(0, Math.min(fromIndex, toIndex, found.points.length - 1));
      const hi = Math.max(0, Math.min(Math.max(fromIndex, toIndex), found.points.length - 1));
      const from = found.points[lo].at;
      const to = found.points[hi].at;
      setSelected({ seriesKey, fromIndex: lo, toIndex: hi });
      if (!replace) drawnRef.current = `${seriesKey}:${lo}:${hi}`;
      setCircleRange?.({ chart, series: seriesKey, fromIndex: lo, toIndex: hi });
      setAmbiguous(null);
      setMessage(null);
      // Moving an end asks again, but the hand is still at work: only a new circle puts the layer to sleep.
      if (!replace) setActive(false);
      onRange?.({ series: seriesKey, from, to });
      openMira({
        points: {
          chart,
          series: seriesKey,
          member_id: null,
          from,
          to,
          period,
          ...(scheme_id ? { scheme_id } : {}),
        },
        dates: found.points.map(p => p.at),
        replace,
      });
    },
    [resolvedSeries, onRange, openMira, chart, period, scheme_id, setCircleRange],
  );

  const scheduleHandleAsk = useCallback(
    (seriesKey: string, fromIdx: number, toIdx: number) => {
      setSelected({ seriesKey, fromIndex: fromIdx, toIndex: toIdx });
      setCircleRange?.({ chart, series: seriesKey, fromIndex: fromIdx, toIndex: toIdx });
      pendingHandleRef.current = { seriesKey, fromIndex: fromIdx, toIndex: toIdx };
      if (handleTimerRef.current) clearTimeout(handleTimerRef.current);
      handleTimerRef.current = setTimeout(() => {
        handleTimerRef.current = null;
        const pending = pendingHandleRef.current;
        pendingHandleRef.current = null;
        if (pending) {
          commitRange(pending.seriesKey, pending.fromIndex, pending.toIndex, true);
        }
      }, 300);
    },
    [chart, commitRange, setCircleRange],
  );

  const flushHandleAsk = useCallback(() => {
    if (handleTimerRef.current) {
      clearTimeout(handleTimerRef.current);
      handleTimerRef.current = null;
    }
    const pending = pendingHandleRef.current;
    pendingHandleRef.current = null;
    if (pending) {
      commitRange(pending.seriesKey, pending.fromIndex, pending.toIndex, true);
    }
  }, [commitRange]);

  const finishShape = useCallback(
    (pts: [number, number][]) => {
      if (pts.length < 4) {
        // A tap: the first one takes the nearest line, the second one stays on it.
        const [px, py] = pts[0] ?? [0, 0];
        let target: (typeof resolvedSeries)[number] | undefined;
        let bestIdx = 0;
        let bestDist = Infinity;
        for (const s of tapStart ? resolvedSeries.filter(item => item.key === tapStart.seriesKey) : resolvedSeries) {
          s.points.forEach((pt, idx) => {
            const d = tapStart ? Math.abs(pt.x - px) : Math.hypot(pt.x - px, pt.y - py);
            if (d < bestDist) {
              bestDist = d;
              bestIdx = idx;
              target = s;
            }
          });
        }
        if (!target) return;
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

  // Esc from anywhere puts the layer back to sleep.
  useEffect(() => {
    if (!active) return;
    const onEsc = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        setActive(false);
        setShape([]);
        setAmbiguous(null);
        setMessage(null);
      }
    };
    // Before the panel hears it: the first Esc is for the layer, the next one closes Mira.
    window.addEventListener("keydown", onEsc, true);
    return () => window.removeEventListener("keydown", onEsc, true);
  }, [active]);

  // Long press (500 ms without moving > 10 px) on the whole chart. An effect of its own: the chart draws itself
  // again under the finger, and that must not stop the clock.
  useEffect(() => {
    const parent = containerRef.current?.parentElement ?? null;
    if (!parent || !status?.enabled || !hasDates) return;

    const onTouchStart = (e: globalThis.PointerEvent) => {
      if (activeRef.current || e.pointerType !== "touch") return;
      touchOrigin.current = { x: e.clientX, y: e.clientY };
      longPressTimer.current = setTimeout(() => {
        longPressTimer.current = null;
        setActive(true);
      }, 500);
    };
    const onTouchMove = (e: globalThis.PointerEvent) => {
      if (!touchOrigin.current || !longPressTimer.current) return;
      if (
        Math.abs(e.clientX - touchOrigin.current.x) > 10 ||
        Math.abs(e.clientY - touchOrigin.current.y) > 10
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
      onTouchEnd();
      parent.removeEventListener("pointerdown", onTouchStart);
      parent.removeEventListener("pointermove", onTouchMove);
      parent.removeEventListener("pointerup", onTouchEnd);
      parent.removeEventListener("pointercancel", onTouchEnd);
    };
  }, [status?.enabled, hasDates]);

  // The keys: C wakes the layer, the arrows move the range, Enter asks.
  useEffect(() => {
    const parent = containerRef.current?.parentElement ?? null;
    if (!parent || !status?.enabled || !hasDates) return;

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const targetEl = e.target as HTMLElement | null;
      if (!active && (e.key === "c" || e.key === "C")) {
        if (targetEl && /^(INPUT|TEXTAREA|SELECT)$/.test(targetEl.tagName)) return;
        e.preventDefault();
        setActive(true);
        selectMiddle();
        return;
      }

      if (!active) return;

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
        if (buttonRef.current && (e.target === buttonRef.current || buttonRef.current.contains(e.target as Node))) {
          return;
        }
        e.preventDefault();
        commitRange(primary.key, curFrom, curTo);
      }
    };

    parent.addEventListener("keydown", onKeyDown);
    return () => parent.removeEventListener("keydown", onKeyDown);
  }, [active, status?.enabled, hasDates, resolvedSeries, selected, commitRange, selectMiddle]);

  if (!status?.enabled || !hasDates) return null;

  const activeSeries = selected ? resolvedSeries.find(s => s.key === selected.seriesKey) : null;
  const pathD =
    shape.length > 1 ? `M${shape.map(p => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join("L")}` : "";

  return (
    <div
      ref={containerRef}
      data-mira-circle={chart}
      className="mira-shot mira-app"
      style={{ position: "static" }}
    >
      <div className="mira-stage">
        <button
          ref={buttonRef}
          className="mira-pl"
          type="button"
          aria-pressed={active}
          onClick={e => {
            setActive(!active);
            setMessage(null);
            setAmbiguous(null);
            setShape([]);
            // Opened with a key (no pointer): give a range whose two ends can be reached with Tab.
            if (!active && e.detail === 0 && !selected) selectMiddle();
          }}
          style={{ position: "absolute", right: 22, top: 20, zIndex: 4, font: "600 13.5px/1.3 var(--mira-b)" }}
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

        {(active || marked) && (
          <svg
            ref={svgRef}
            data-testid={active ? "mira-circle-overlay" : "mira-circle-mark"}
            viewBox={`0 0 ${width} ${height}`}
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
              // Asleep the drawing only shows: the chart under it keeps its hover, clicks and scrolling.
              ...(active ? { touchAction: "none", cursor: "crosshair" } : { pointerEvents: "none" }),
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
                fromLabel={copy.circleFrom}
                toLabel={copy.circleTo}
                onChange={(fromIdx, toIdx) => { setShape([]); scheduleHandleAsk(activeSeries.key, fromIdx, toIdx); }}
                onCommit={flushHandleAsk}
              />
            )}
            {pathD && (
              <path
                pointerEvents="none"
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

        {active && (message || (ambiguous && ambiguous.length > 1)) && (
          <div
            style={{
              position: "absolute",
              left: 12,
              bottom: 12,
              zIndex: 4,
              background: "var(--mira-pn)",
              border: "1px solid var(--mira-ln2)",
              borderRadius: 12,
              padding: "10px 14px",
              color: "var(--mira-tx)",
              font: "500 13.5px/1.4 var(--mira-b)",
              maxWidth: "calc(100% - 24px)",
            }}
          >
            {message && <div>{message}</div>}
            {ambiguous && ambiguous.length > 1 && (
              <div className="mira-bt" role="group" aria-label={copy.circleWhichLine} style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 8 }}>
                {ambiguous.map(key => {
                  const s = resolvedSeries.find(item => item.key === key);
                  return (
                    <button
                      key={key}
                      type="button"
                      className="mira-pl"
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
          </div>
        )}

        <div aria-live="polite" className="mira-vh">
          {message ?? ""}
        </div>
      </div>
    </div>
  );
}
