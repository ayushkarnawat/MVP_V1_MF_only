import { useEffect, useRef, useState } from "react";
import { buildPointerPath } from "./path";

type Box = [number, number, number, number];

export interface PointerProps {
  card: string | null;
  onMissing?: (card: string) => void;
  onDismiss?: () => void;
}

export function Pointer({ card, onMissing, onDismiss }: PointerProps) {
  const [box, setBox] = useState<Box | null>(null);
  const [progress, setProgress] = useState(0);
  const [reduced, setReduced] = useState(false);
  const [viewport, setViewport] = useState(() => ({
    w: typeof window !== "undefined" ? window.innerWidth : 1440,
    h: typeof window !== "undefined" ? window.innerHeight : 900,
  }));

  // The callers pass new functions with every drawing. The search and the path must not start again for that.
  const calls = useRef({ onMissing, onDismiss });
  calls.current = { onMissing, onDismiss };

  useEffect(() => {
    if (!card) return;
    const isReduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
    setReduced(isReduced);
    setProgress(isReduced ? 1 : 0);

    let undo = () => {};
    let tries = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let rafId: number | undefined;

    const attach = (target: HTMLElement) => {
      target.scrollIntoView?.({ behavior: isReduced ? "auto" : "smooth", block: "nearest" });
      const update = () => {
        if (!target.isConnected) {
          calls.current.onDismiss?.();
          return;
        }
        setViewport(old => (old.w === window.innerWidth && old.h === window.innerHeight ? old : { w: window.innerWidth, h: window.innerHeight }));
        const rect = target.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
          const next: Box = [rect.left, rect.top, rect.width, rect.height];
          setBox(old => (old && old.every((v, i) => v === next[i]) ? old : next));
        }
      };
      update();
      window.addEventListener("resize", update);
      window.addEventListener("scroll", update, true);

      let observer: MutationObserver | undefined;
      if (typeof MutationObserver !== "undefined" && document.body) {
        observer = new MutationObserver(update);   // data that loads above the card moves it
        observer.observe(document.body, { childList: true, subtree: true });
      }

      if (!isReduced) {
        const start = performance.now();
        const step = (now: number) => {
          const t = Math.min(1, (now - start) / 900);
          setProgress(t);
          if (t < 1) {
            rafId = requestAnimationFrame(step);
          }
        };
        rafId = requestAnimationFrame(step);
      }

      const dismissOnClick = (e: globalThis.PointerEvent) => {
        // In Mira's own box the user may be saying "go".
        if (e.target instanceof Element && e.target.closest(".mira-mp")) return;
        calls.current.onDismiss?.();
      };
      const dismissOnEsc = (e: KeyboardEvent) => {
        if (e.key === "Escape") calls.current.onDismiss?.();
      };
      window.addEventListener("pointerdown", dismissOnClick);
      window.addEventListener("keydown", dismissOnEsc);

      undo = () => {
        window.removeEventListener("resize", update);
        window.removeEventListener("scroll", update, true);
        window.removeEventListener("pointerdown", dismissOnClick);
        window.removeEventListener("keydown", dismissOnEsc);
        observer?.disconnect();
        if (rafId !== undefined) cancelAnimationFrame(rafId);
      };
    };

    const look = () => {
      const target = [...document.querySelectorAll<HTMLElement>("[data-mira-card]")].find(
        el => el.dataset.miraCard === card,
      );
      if (target) {
        attach(target);
      } else if (++tries < 25) {
        timer = setTimeout(look, 200);
      } else {
        calls.current.onMissing?.(card);
      }
    };

    look();

    return () => {
      clearTimeout(timer);
      undo();
      setBox(null);
      setProgress(0);
    };
  }, [card]);

  if (!box) return null;

  const vw = viewport.w;
  const vh = viewport.h;
  const startPt = { x: Math.max(0, vw - 460), y: Math.max(0, vh * 0.7) };
  const endPt = { x: box[0] + box[2] / 2, y: box[1] + box[3] / 2 };
  const ptrX = startPt.x + (endPt.x - startPt.x) * progress;
  const ptrY = startPt.y + (endPt.y - startPt.y) * progress;
  const pathD = buildPointerPath(startPt, endPt);

  return (
    <>
      <div
        className="mira-lit"
        aria-hidden="true"
        style={{
          left: `${box[0]}px`,
          top: `${box[1]}px`,
          width: `${box[2]}px`,
          height: `${box[3]}px`,
        }}
      />
      {!reduced && (
        <>
          <svg
            className="mira-las"
            style={{ width: `${vw}px`, height: `${vh}px` }}
            viewBox={`0 0 ${vw} ${vh}`}
            aria-hidden="true"
          >
            <path style={{ fill: "none", strokeDasharray: "3 11" }} d={pathD} />
          </svg>
          <svg
            className="mira-ptr"
            aria-hidden="true"
            style={{ left: `${ptrX - 10}px`, top: `${ptrY - 6}px` }}
            viewBox="0 0 24 24"
          >
            <path d="M4 2l15 11-7 1-4 7z" />
          </svg>
        </>
      )}
    </>
  );
}
