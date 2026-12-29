import type { KeyboardEvent, PointerEvent } from "react";

export interface RangeHandlesProps {
  points: { x: number; y: number; at: string }[];
  fromIndex: number;
  toIndex: number;
  top: number;
  plotHeight: number;
  color: string;
  fromLabel?: string;
  toLabel?: string;
  onChange: (fromIndex: number, toIndex: number) => void;
  onCommit?: () => void;
}

export function RangeHandles({
  points,
  fromIndex,
  toIndex,
  top,
  plotHeight,
  color,
  fromLabel = "From",
  toLabel = "To",
  onChange,
  onCommit,
}: RangeHandlesProps) {
  if (points.length === 0) return null;
  const lo = Math.max(0, Math.min(fromIndex, toIndex, points.length - 1));
  const hi = Math.max(0, Math.min(Math.max(fromIndex, toIndex), points.length - 1));
  const startPt = points[lo];
  const endPt = points[hi];
  const rectX = Math.min(startPt.x, endPt.x);
  const rectWidth = Math.max(0, Math.abs(endPt.x - startPt.x));

  const indexFromClientX = (clientX: number, svg: SVGSVGElement | null): number | null => {
    if (!svg || points.length <= 1) return null;
    const rect = svg.getBoundingClientRect();
    if (rect.width <= 0) return null;   // not on the screen any more: no place to read
    const viewBox = svg.viewBox?.baseVal;
    const vbWidth = viewBox && viewBox.width > 0 ? viewBox.width : rect.width;
    const svgX = ((clientX - rect.left) / rect.width) * vbWidth;
    let bestIdx = 0;
    let bestDist = Infinity;
    for (let i = 0; i < points.length; i++) {
      const dist = Math.abs(points[i].x - svgX);
      if (dist < bestDist) {
        bestDist = dist;
        bestIdx = i;
      }
    }
    return bestIdx;
  };

  const handleDrag = (which: "from" | "to") => (e: PointerEvent<SVGCircleElement>) => {
    e.stopPropagation();
    const circle = e.currentTarget;
    const svg = circle.ownerSVGElement;
    try {
      circle.setPointerCapture(e.pointerId);
    } catch {
      // Ignore in test environments without pointer capture.
    }
    const onMove = (ev: globalThis.PointerEvent) => {
      const idx = indexFromClientX(ev.clientX, svg);
      if (idx === null) return;
      if (which === "from") {
        onChange(Math.min(idx, hi), hi);
      } else {
        onChange(lo, Math.max(idx, lo));
      }
    };
    const onUp = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      onCommit?.();
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  };

  const handleKey = (which: "from" | "to") => (e: KeyboardEvent<SVGCircleElement>) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    e.stopPropagation();
    const delta = e.key === "ArrowLeft" ? -1 : 1;
    if (which === "from") {
      onChange(Math.max(0, Math.min(hi, lo + delta)), hi);
    } else {
      onChange(lo, Math.max(lo, Math.min(points.length - 1, hi + delta)));
    }
  };

  return (
    <g id="mira-czh">
      <rect
        x={rectX}
        y={top}
        width={rectWidth}
        height={Math.max(0, plotHeight)}
        fill="#22C55E"
        opacity=".12"
      />
      <circle
        cx={startPt.x}
        cy={startPt.y}
        r={6}
        fill={color}
        tabIndex={0}
        role="slider"
        aria-label={fromLabel}
        aria-valuemin={0}
        aria-valuemax={points.length - 1}
        aria-valuenow={lo}
        aria-valuetext={startPt.at}
        style={{ cursor: "ew-resize", pointerEvents: "auto", touchAction: "none" }}
        onPointerDown={handleDrag("from")}
        onKeyDown={handleKey("from")}
      />
      <circle
        cx={endPt.x}
        cy={endPt.y}
        r={6}
        fill={color}
        tabIndex={0}
        role="slider"
        aria-label={toLabel}
        aria-valuemin={0}
        aria-valuemax={points.length - 1}
        aria-valuenow={hi}
        aria-valuetext={endPt.at}
        style={{ cursor: "ew-resize", pointerEvents: "auto", touchAction: "none" }}
        onPointerDown={handleDrag("to")}
        onKeyDown={handleKey("to")}
      />
    </g>
  );
}
