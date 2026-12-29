import { useEffect, useRef, useState } from "react";
import type { Slider } from "./types";

/** Slider values while they move. 300 ms after the last move `send` gets the values of ALL sliders. */
export function useSliders(sliders: Slider[] | undefined, send?: (values: Record<string, string>) => void) {
  const [moved, setMoved] = useState<Record<string, string>>({});
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const latest = useRef({ moved, sliders, send });
  latest.current = { moved, sliders, send };

  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  // A new answer brings its own values, unless something is still being moved.
  useEffect(() => { if (!timer.current) setMoved({}); }, [sliders]);

  const valueOf = (s: Slider) => moved[s.key] ?? s.value;
  const values = () => Object.fromEntries((latest.current.sliders ?? []).map(s => [s.key, latest.current.moved[s.key] ?? s.value]));
  const move = (key: string, value: string) => {
    latest.current.moved = { ...latest.current.moved, [key]: value };
    setMoved(latest.current.moved);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      timer.current = null;
      latest.current.send?.(values());
    }, 300);
  };
  return { valueOf, values, move };
}
