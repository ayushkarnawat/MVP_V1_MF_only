import { useEffect, useState } from "react";
import { MIRA_COPY } from "../copy";
import type { Chip, Lang } from "../types";

export const DEFAULT_WAVE_HEIGHTS = [
  8, 16, 28, 20, 34, 44, 30, 18, 26, 40, 50, 36, 22, 30, 18, 26, 38, 24, 14, 8,
];

export interface HeardProps {
  text: string;
  chips: Chip[];
  language?: Lang;
  bars?: number[];
  staticMode?: boolean;
  pending?: boolean;
  paused?: boolean;
  onSubmit?: (text: string) => void;
  onCancel?: () => void;
}

export function Heard({
  text,
  chips,
  language = "en",
  bars = DEFAULT_WAVE_HEIGHTS,
  staticMode = false,
  pending = false,
  paused = false,
  onSubmit,
  onCancel,
}: HeardProps) {
  const copy = MIRA_COPY[language];
  const [draft, setDraft] = useState(text);
  const [editing, setEditing] = useState(false);
  const [focused, setFocused] = useState(false);

  useEffect(() => {
    setDraft(text);
  }, [text]);

  useEffect(() => {
    if (staticMode || !pending || editing || focused || paused) return;
    const timer = setTimeout(() => {
      if (draft.trim()) {
        onSubmit?.(draft.trim());
      }
    }, 1500);
    return () => clearTimeout(timer);
  }, [staticMode, pending, editing, focused, paused, draft, onSubmit]);

  if (staticMode || !pending) {
    return (
      <div className="mira-heard">
        <div className="mira-wv">
          {bars.map((h, i) => (
            <i key={i} style={{ height: `${h}px` }} />
          ))}
        </div>
        <small>{copy.heardHint}</small>
        <div className="mira-qq" style={{ margin: "4px 0 10px" }}>
          {draft}
        </div>
        <div className="mira-chx">
          {chips.map((c, i) => (
            <span key={i}>{c.label}</span>
          ))}
        </div>
      </div>
    );
  }

  const words = draft.split(/\s+/).filter(Boolean);

  return (
    <div
      className="mira-heard"
      onFocusCapture={() => setFocused(true)}
      onBlurCapture={e => {
        if (!e.currentTarget.contains(e.relatedTarget as Node | null)) {
          setFocused(false);
          setEditing(false);
        }
      }}
    >
      <div className="mira-wv">
        {bars.map((h, i) => (
          <i key={i} style={{ height: `${h}px` }} />
        ))}
      </div>
      <small>{copy.heardHint}</small>
      {editing ? (
        <div className="mira-qq" style={{ margin: "4px 0 10px" }}>
          <input
            type="text"
            value={draft}
            autoFocus
            aria-label={copy.askAriaLabel}
            onChange={e => setDraft(e.target.value)}
            onKeyDown={e => {
              if (e.key === "Enter") {
                e.preventDefault();
                setEditing(false);
                if (draft.trim()) onSubmit?.(draft.trim());
              }
            }}
          />
        </div>
      ) : (
        <div className="mira-qq" style={{ margin: "4px 0 10px" }}>
          {words.map((word, idx) => (
            <span key={idx}>
              <button type="button" onClick={() => setEditing(true)}>
                {word}
              </button>
              {idx < words.length - 1 ? " " : ""}
            </span>
          ))}
        </div>
      )}
      <div className="mira-chx">
        {chips.map((c, i) => (
          <span key={i}>{c.label}</span>
        ))}
      </div>
      {onCancel && (
        <div className="mira-lgb">
          <button type="button" className="mira-pl" onClick={onCancel}>
            {copy.cancel}
          </button>
        </div>
      )}
    </div>
  );
}
