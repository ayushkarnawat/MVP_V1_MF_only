import { useEffect, useState } from "react";

type Box = [number, number, number, number];

function outline(target: HTMLElement, setBox: (box: Box) => void): () => void {
  const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
  target.scrollIntoView?.({ behavior: reduced ? "auto" : "smooth", block: "nearest" });
  const update = () => {
    const rect = target.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) setBox([rect.left, rect.top, rect.width, rect.height]);
  };
  update();
  window.addEventListener("resize", update);
  window.addEventListener("scroll", update, true);
  return () => {
    window.removeEventListener("resize", update);
    window.removeEventListener("scroll", update, true);
  };
}

export function Highlight({ card }: { card: string | null }) {
  const [box, setBox] = useState<Box | null>(null);

  useEffect(() => {
    if (!card) return;
    let undo = () => {};
    let tries = 0;
    // The page of this card may still be loading: look for up to 5 seconds.
    const look = () => {
      const target = [...document.querySelectorAll<HTMLElement>("[data-mira-card]")].find(el => el.dataset.miraCard === card);
      if (target) undo = outline(target, setBox);
      else if (++tries < 25) timer = setTimeout(look, 200);
    };
    let timer: ReturnType<typeof setTimeout> | undefined;
    look();
    return () => {
      clearTimeout(timer);
      undo();
      setBox(null);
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
