import type { Tone } from "../types";

export function Figure({
  value,
  tone,
  caption,
}: {
  value: string;
  tone: Tone;
  caption?: string;
}) {
  return (
    <>
      {caption && <p style={{ margin: 0 }}>{caption}</p>}
      <div
        className={tone === "up" ? "mira-num mira-p" : "mira-num"}
        style={tone === "down" ? { color: "var(--mira-ng)" } : undefined}
      >
        {value}
      </div>
    </>
  );
}
