import { type KeyboardEvent, type MouseEvent, useEffect, useMemo, useRef, useState } from "react";
import { MIRA_COPY } from "../copy";
import type { Lang, LivesOut } from "../types";
import { GoalPicker, type GoalScenario } from "./GoalPicker";
import { maskMoney } from "./mask";

const NO_COLUMNS: LivesOut["columns"] = [];

const CW = 670;
const CH = 360;
const DP = 2;
const ANIM_MS = 520;

interface DotPos {
  lifeId: number;
  X: number;
  Y: number;
  x: number;
  y: number;
  ok: boolean;
}

export interface DotsProps {
  title: string;
  activeKey: string;
  scenarios: GoalScenario[];
  /** Null while nothing has come yet. */
  lives: LivesOut | null;
  /** Too little history. The server decides and says why. */
  missing?: { title: string; text: string } | null;
  selectedLife?: number | null;
  /** The figures belong to older choices: shown faded. */
  stale?: boolean;
  busy?: boolean;
  error?: string | null;
  onRetry?: () => void;
  hidden?: boolean;
  staticMode?: boolean;
  language?: Lang;
  onSelectScenario: (key: string) => void;
  onSelectLife: (lifeId: number) => void;
}

function layoutDots(columns: LivesOut["columns"]): { dots: DotPos[]; r: number; markerX: number; leftLabel: string; rightLabel: string } {
  const B = Math.max(1, columns.length);
  const w = (CW - 20) / B;
  const mx = Math.max(1, ...columns.map(c => c.life_ids.length));
  const col = Math.max(1, Math.ceil((mx * 7) / (CH - 64)));
  const rh = (CH - 64) / Math.ceil(mx / col);
  const r = Math.max(0.7, Math.min(w / col / 2 - 0.5, rh / 2 - 0.3, 5.5));

  const dots: DotPos[] = [];
  let firstOkCol = -1;

  columns.forEach((c, b) => {
    if (c.ok && firstOkCol === -1) firstOkCol = b;
    c.life_ids.forEach((lifeId, h) => {
      const j = h % col;
      const row = Math.floor(h / col);
      const X = 10 + b * w + w / 2 + (j - (col - 1) / 2) * (w / col);
      const Y = CH - 34 - row * rh;
      dots.push({ lifeId, X, Y, x: X, y: Y, ok: c.ok });
    });
  });

  const markerIdx = firstOkCol >= 0 ? firstOkCol : Math.floor(B / 2);
  const markerX = 10 + (markerIdx / B) * (CW - 20);
  const leftLabel = columns[0]?.from ?? "";
  const rightLabel = columns[columns.length - 1]?.to ?? "";

  return { dots, r, markerX, leftLabel, rightLabel };
}

export function Dots({
  title,
  activeKey,
  scenarios,
  lives,
  missing = null,
  selectedLife = null,
  stale = false,
  busy = false,
  error = null,
  onRetry,
  hidden = false,
  staticMode = false,
  language = "en",
  onSelectScenario,
  onSelectLife,
}: DotsProps) {
  const copy = MIRA_COPY[language];
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const prevPosRef = useRef<Map<number, [number, number]>>(new Map());
  const animRef = useRef<number | null>(null);
  const [cursorIdx, setCursorIdx] = useState<number>(-1);

  const columns = lives?.columns ?? NO_COLUMNS;
  const markerText = maskMoney(lives?.markers[0]?.label ?? "", hidden);
  const nothing = missing !== null || columns.length === 0;
  const layout = useMemo(() => layoutDots(columns), [columns]);

  useEffect(() => {
    if (selectedLife == null) return;
    const idx = layout.dots.findIndex(d => d.lifeId === selectedLife);
    if (idx >= 0) setCursorIdx(idx);
  }, [selectedLife, layout.dots]);

  useEffect(() => {
    if (nothing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reducedMotion =
      staticMode ||
      (typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);

    const cssVar = (name: string, fallback: string) => {
      if (typeof getComputedStyle !== "function") return fallback;
      const val = getComputedStyle(canvas).getPropertyValue(name).trim();
      return val || fallback;
    };

    const paint = (f: number) => {
      ctx.setTransform(DP, 0, 0, DP, 0, 0);
      ctx.clearRect(0, 0, CW, CH);

      const ac = cssVar("--mira-ac", "#22C55E");
      const ts = cssVar("--mira-ts", "#6B6B6B");
      const tx = cssVar("--mira-tx", "#111111");
      const ln2 = cssVar("--mira-ln2", "#DFDFDF");

      ctx.lineWidth = 1;
      ctx.strokeStyle = ln2;
      ctx.beginPath();
      ctx.moveTo(10, CH - 26);
      ctx.lineTo(CW - 10, CH - 26);
      ctx.stroke();

      const fadeMul = stale ? 0.45 : 1;
      const prevMap = prevPosRef.current;

      layout.dots.forEach(dot => {
        const prev = prevMap.get(dot.lifeId) ?? [CW / 2, -20];
        dot.x = prev[0] + (dot.X - prev[0]) * f;
        dot.y = prev[1] + (dot.Y - prev[1]) * f;
        ctx.globalAlpha = (dot.ok ? 1 : 0.45) * fadeMul;
        ctx.fillStyle = dot.ok ? ac : ts;
        ctx.beginPath();
        ctx.arc(dot.x, dot.y, layout.r, 0, Math.PI * 2);
        ctx.fill();
      });

      ctx.globalAlpha = 1;
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = tx;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(layout.markerX, 26);
      ctx.lineTo(layout.markerX, CH - 26);
      ctx.stroke();
      ctx.setLineDash([]);

      if (markerText) {
        ctx.font = "600 13px Manrope,sans-serif";
        ctx.fillStyle = tx;
        ctx.textAlign = "center";
        const hw = ctx.measureText(markerText).width / 2 + 6;
        ctx.fillText(markerText, Math.max(hw, Math.min(CW - hw, layout.markerX)), 18);
      }

      ctx.font = "500 12.5px Manrope,sans-serif";
      ctx.fillStyle = ts;
      ctx.textAlign = "left";
      if (layout.leftLabel) ctx.fillText(hidden ? "••••" : layout.leftLabel, 10, CH - 8);
      ctx.textAlign = "right";
      if (layout.rightLabel) ctx.fillText(hidden ? "••••" : layout.rightLabel, CW - 10, CH - 8);

      if (selectedLife != null) {
        const sel = layout.dots.find(d => d.lifeId === selectedLife);
        if (sel) {
          ctx.strokeStyle = tx;
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.arc(sel.x, sel.y, layout.r + 4, 0, Math.PI * 2);
          ctx.stroke();
        }
      }
    };

    if (animRef.current != null) cancelAnimationFrame(animRef.current);

    if (reducedMotion || prevPosRef.current.size === 0 || typeof requestAnimationFrame !== "function") {
      paint(1);
      const nextMap = new Map<number, [number, number]>();
      layout.dots.forEach(d => nextMap.set(d.lifeId, [d.X, d.Y]));
      prevPosRef.current = nextMap;
      return;
    }

    let t0: number | null = null;
    const step = (t: number) => {
      if (t0 === null) t0 = t;
      const raw = Math.min(1, (t - t0) / ANIM_MS);
      const eased = 1 - Math.pow(1 - raw, 3);
      paint(eased);
      const nextMap = new Map<number, [number, number]>();
      layout.dots.forEach(d => nextMap.set(d.lifeId, [d.x, d.y]));
      prevPosRef.current = nextMap;
      if (raw < 1) {
        animRef.current = requestAnimationFrame(step);
      }
    };
    animRef.current = requestAnimationFrame(step);

    return () => {
      if (animRef.current != null) cancelAnimationFrame(animRef.current);
    };
  }, [nothing, layout, markerText, selectedLife, stale, hidden, staticMode]);

  const handleCanvasClick = (e: MouseEvent<HTMLCanvasElement>) => {
    if (staticMode || layout.dots.length === 0) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const x = ((e.clientX - rect.left) * CW) / rect.width;
    const y = ((e.clientY - rect.top) * CH) / rect.height;
    let bestId: number | null = null;
    let bestDist = 700;
    for (const d of layout.dots) {
      const dist = (d.x - x) * (d.x - x) + (d.y - y) * (d.y - y);
      if (dist < bestDist) {
        bestDist = dist;
        bestId = d.lifeId;
      }
    }
    if (bestId != null) {
      onSelectLife(bestId);
    }
  };

  const handleCanvasKeyDown = (e: KeyboardEvent<HTMLCanvasElement>) => {
    if (staticMode || layout.dots.length === 0) return;
    let nextIdx = cursorIdx;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") {
      e.preventDefault();
      nextIdx = cursorIdx < 0 ? 0 : Math.min(layout.dots.length - 1, cursorIdx + 1);
    } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
      e.preventDefault();
      nextIdx = cursorIdx < 0 ? 0 : Math.max(0, cursorIdx - 1);
    } else if (e.key === "Home") {
      e.preventDefault();
      nextIdx = 0;
    } else if (e.key === "End") {
      e.preventDefault();
      nextIdx = layout.dots.length - 1;
    } else {
      return;
    }
    setCursorIdx(nextIdx);
    onSelectLife(layout.dots[nextIdx].lifeId);
  };

  const t0 = lives?.tiles[0] ?? { label: "", value: "" };
  const t1 = lives?.tiles[1] ?? { label: "", value: "" };
  const t2 = lives?.tiles[2] ?? { label: "", value: "" };

  return (
    <div className="mira-crd">
      <h4 id="mira-lvh">{title}</h4>
      <GoalPicker scenarios={scenarios} activeKey={activeKey} language={language} onSelect={onSelectScenario} />
      {error && (
        <div className="mira-miss" role="alert">
          {error}{" "}
          <button type="button" className="mira-pl" onClick={onRetry}>{copy.livesRetry}</button>
        </div>
      )}
      {missing ? (
        <div className="mira-miss">
          <b>{missing.title}</b>
          {missing.text}
        </div>
      ) : nothing ? (
        busy && <p role="status">{copy.loading}</p>
      ) : (
        <canvas
          ref={canvasRef}
          id="mira-lvc"
          role="img"
          width={CW * DP}
          height={CH * DP}
          tabIndex={staticMode ? undefined : 0}
          aria-busy={busy || undefined}
          aria-label={`${copy.livesCanvasAria.replace("{reached}", String(lives?.reached ?? 0))}${staticMode ? "" : ` ${maskMoney(lives?.sentence ?? "", hidden).replaceAll("**", "")}`}`}
          onClick={handleCanvasClick}
          onKeyDown={handleCanvasKeyDown}
        />
      )}
      <div className="mira-st3" style={nothing ? { display: "none" } : stale ? { opacity: 0.45 } : undefined}>
        <div>
          <small id="mira-lk1">{t0.label}</small>
          <b id="mira-lok">{hidden ? "••••" : t0.value}</b>
        </div>
        <div>
          <small id="mira-lk2">{t1.label}</small>
          <b id="mira-lmid">{hidden ? "••••" : t1.value}</b>
        </div>
        <div>
          <small id="mira-lk3">{t2.label}</small>
          <b id="mira-lbad">{hidden ? "••••" : t2.value}</b>
        </div>
      </div>
    </div>
  );
}
