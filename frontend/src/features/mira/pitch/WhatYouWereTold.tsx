import { Fragment } from "react";

export interface PitchClaim {
  start: number;
  end: number;
  number: number;
}

export interface WhatYouWereToldProps {
  text: string;
  claims: PitchClaim[];
  attribution?: string | null;
  onEdit?: () => void;
}

/**
 * Cuts pitch text at claim [start, end) offsets and renders plain text + <mark><sup>n</sup></mark>.
 * Overlapping or out-of-range claims are clamped so text is never duplicated, dropped, or treated as HTML.
 */
export function WhatYouWereTold({ text, claims, attribution, onEdit }: WhatYouWereToldProps) {
  const paragraphs = text.split("\n");
  let offset = 0;

  return (
    <div
      className="mira-wa"
      tabIndex={onEdit ? 0 : undefined}
      role={onEdit ? "button" : undefined}
      onClick={onEdit}
      onKeyDown={onEdit ? e => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onEdit();
        }
      } : undefined}
    >
      {paragraphs.map((para, pIdx) => {
        const pStart = offset;
        const pEnd = pStart + para.length;
        offset = pEnd + 1; // +1 for the "\n"

        const relevant = claims
          .map(c => ({
            start: Math.max(pStart, Math.min(pEnd, c.start)),
            end: Math.max(pStart, Math.min(pEnd, c.end)),
            number: c.number,
          }))
          .filter(c => c.end > c.start)
          .sort((a, b) => a.start - b.start || b.end - a.end);

        const nodes: Array<{ kind: "text"; value: string } | { kind: "mark"; value: string; number: number }> = [];
        let cursor = pStart;

        for (const c of relevant) {
          const start = Math.max(cursor, c.start);
          if (start >= c.end) continue;
          if (start > cursor) {
            nodes.push({ kind: "text", value: text.slice(cursor, start) });
          }
          nodes.push({ kind: "mark", value: text.slice(start, c.end), number: c.number });
          cursor = c.end;
        }
        if (cursor < pEnd) {
          nodes.push({ kind: "text", value: text.slice(cursor, pEnd) });
        }

        return (
          <p key={pIdx}>
            {nodes.map((node, nIdx) =>
              node.kind === "text" ? (
                <Fragment key={nIdx}>{node.value}</Fragment>
              ) : (
                <mark key={nIdx}>
                  {node.value}
                  <sup>{node.number}</sup>
                </mark>
              ),
            )}
          </p>
        );
      })}
      {attribution ? <small>{attribution}</small> : null}
    </div>
  );
}
