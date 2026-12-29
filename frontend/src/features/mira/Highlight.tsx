import { useEffect, useState } from "react";

export function Highlight({ card }: { card: string | null }) {
  const [box, setBox] = useState<[number, number, number, number] | null>(null);

  useEffect(() => {
    if (!card || typeof document === "undefined") {
      setBox(null);
      return;
    }
    const target = document.querySelector(`[data-mira-card="${card}"]`) as HTMLElement | null;
    if (!target) {
      setBox(null);
      return;
    }
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
    target.scrollIntoView?.({ behavior: reduced ? "auto" : "smooth", block: "nearest" });
    const update = () => {
      const rect = target.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        setBox([rect.left, rect.top, rect.width, rect.height]);
      }
    };
    update();
    window.addEventListener("resize", update);
    window.addEventListener("scroll", update, true);
    return () => {
      window.removeEventListener("resize", update);
      window.removeEventListener("scroll", update, true);
    };
  }, [card]);

  if (!box) return null;
  return (
    <div
      className="mira-lit"
      aria-hidden="true"
      style={{ left: `${box[0]}px`, top: `${box[1]}px`, width: `${box[2]}px`, height: `${box[3]}px` }}
    />
  );
}
