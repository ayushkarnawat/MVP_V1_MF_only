import { Fragment, useEffect, useState } from "react";
import { BoldText } from "./BoldText";
import { Chart } from "./blocks/Chart";
import { Figure } from "./blocks/Figure";
import { NextRow } from "./blocks/NextRow";
import { Quote } from "./blocks/Quote";
import { Rows } from "./blocks/Rows";
import type { Block, Do, Turn } from "./types";

export interface TalkProps {
  turns: Turn[];
  staticMode?: boolean;
  checked?: boolean;
  checkFailed?: boolean;
  onAction?: (d: Do) => void;
}

function TalkText({ text }: { text: string }) {
  const parts = text.split(/(<q>[^<]+<\/q>)/g);
  return (
    <>
      {parts.map((part, i) => {
        if (part.startsWith("<q>") && part.endsWith("</q>") && part.length > 7) {
          return <q key={i}>{part.slice(3, -4)}</q>;
        }
        return (
          <Fragment key={i}>
            <BoldText text={part} />
          </Fragment>
        );
      })}
    </>
  );
}

function isDataBlock(block: Block): boolean {
  return block.type === "figure" || block.type === "rows" || block.type === "chart" || block.type === "quote";
}

function renderDataBlock(block: Block, key: number, staticMode: boolean, onAction?: (d: Do) => void) {
  switch (block.type) {
    case "figure":
      return <Figure key={key} value={block.value} tone={block.tone} caption={block.caption} />;
    case "rows":
      return <Rows key={key} style={block.style} head={block.head} rows={block.rows} staticMode={staticMode} onAction={onAction} />;
    case "chart":
      return <Chart key={key} chart={block.chart} points={block.points} plain={block.plain} tabs={block.tabs} sliders={block.sliders} staticMode={staticMode} />;
    case "quote":
      return <Quote key={key} kind={block.kind} text={block.text} small={block.small} rows={block.rows} />;
    default:
      return null;
  }
}

export function Talk({
  turns,
  staticMode = false,
  checked = true,
  checkFailed = false,
  onAction,
}: TalkProps) {
  const reducedMotion = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const [wordsReady, setWordsReady] = useState(staticMode || reducedMotion || (checked && !checkFailed));

  useEffect(() => {
    if (checkFailed || !checked) {
      setWordsReady(false);
      return;
    }
    if (staticMode || reducedMotion) {
      setWordsReady(true);
      return;
    }
    const timer = setTimeout(() => setWordsReady(true), 120);
    return () => clearTimeout(timer);
  }, [checked, checkFailed, staticMode, reducedMotion]);

  const showWords = checked && !checkFailed && wordsReady;
  const hasStructuredList = turns.some(t => t.blocks.some(b => b.type === "rows" || (b.type === "next" && b.style === "foot")));

  if (hasStructuredList && turns.length === 1) {
    const turn = turns[0];
    const firstSentenceIdx = turn.blocks.findIndex(b => b.type === "sentence");
    const introSentence = firstSentenceIdx >= 0 ? turn.blocks[firstSentenceIdx] : null;
    const afterBlocks = turn.blocks.filter((_, i) => i !== firstSentenceIdx);

    return (
      <>
        <div className="mira-cv">
          <p className="mira-me">{turn.question}</p>
          {showWords && introSentence?.type === "sentence" && (
            <p className="mira-mi">
              <TalkText text={introSentence.text} />
            </p>
          )}
        </div>
        {afterBlocks.map((block, i) => {
          if (isDataBlock(block)) {
            return renderDataBlock(block, i, staticMode, onAction);
          }
          if (!showWords) return null;
          if (block.type === "sentence") {
            return (
              <p key={i} className="mira-mi" style={{ marginTop: 14 }}>
                <TalkText text={block.text} />
              </p>
            );
          }
          if (block.type === "next") {
            if (block.style === "pills") {
              return (
                <div key={i} className="mira-lgb" style={{ marginBottom: 14 }}>
                  {block.items.map((item, j) => (
                    <button
                      key={j}
                      className={item.primary ? "mira-pl mira-s" : "mira-pl"}
                      type="button"
                      tabIndex={staticMode ? -1 : undefined}
                      onClick={() => onAction?.(item.do)}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>
              );
            }
            return <NextRow key={i} style={block.style} check={block.check} items={block.items} staticMode={staticMode} onAction={onAction} />;
          }
          return null;
        })}
      </>
    );
  }

  return (
    <div className="mira-cv">
      {turns.map((turn, tIndex) => {
        const dataBlocks = turn.blocks.filter(isDataBlock);
        const wordBlocks = showWords ? turn.blocks.filter(b => !isDataBlock(b)) : [];
        const ordered = [...dataBlocks, ...wordBlocks];
        return (
          <Fragment key={turn.id || tIndex}>
            <p className="mira-me">{turn.question}</p>
            {ordered.map((block, bIndex) => {
              if (isDataBlock(block)) {
                return renderDataBlock(block, bIndex, staticMode, onAction);
              }
              if (block.type === "sentence") {
                return (
                  <p key={bIndex} className="mira-mi">
                    <TalkText text={block.text} />
                  </p>
                );
              }
              if (block.type === "next") {
                return <NextRow key={bIndex} style={block.style} check={block.check} items={block.items} staticMode={staticMode} onAction={onAction} />;
              }
              return null;
            })}
          </Fragment>
        );
      })}
    </div>
  );
}
