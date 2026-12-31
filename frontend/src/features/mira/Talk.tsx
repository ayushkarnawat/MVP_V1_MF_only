import { Fragment, useEffect, useState } from "react";
import { BoldText } from "./BoldText";
import { AnswerBlocks, type AnswerBlocksProps } from "./AnswerBlocks";
import type { Again } from "./blocks/Chart";
import { NextRow } from "./blocks/NextRow";
import type { Block, Do, Turn } from "./types";

export interface TalkProps {
  turns: Turn[];
  staticMode?: boolean;
  busy?: boolean;
  onAgain?: (again: Again) => void;
  onAction?: (d: Do, label?: string) => void;
  jobs?: AnswerJobs;
}

/** What a job card inside an answer needs to follow its job. */
export type AnswerJobs = Pick<AnswerBlocksProps, "jobs" | "readOnDeviceJobs" | "onJobUpdate" | "onJobDone" | "onJobUndone">;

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

const isWords = (block: Block) => block.type === "sentence" || block.type === "next";

export function Talk({
  turns,
  staticMode = false,
  busy,
  onAgain,
  onAction,
  jobs,
}: TalkProps) {
  const reducedMotion = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  // An answer comes only after the server has checked its words; if they failed, it has figures and no words.
  const [showWords, setShowWords] = useState(staticMode || reducedMotion);
  useEffect(() => {
    if (showWords) return;
    const timer = setTimeout(() => setShowWords(true), 120);   // figures first, then the words
    return () => clearTimeout(timer);
  }, [showWords]);

  const data = (block: Block, key: number) => (
    <AnswerBlocks key={key} bare blocks={[block]} staticMode={staticMode} busy={busy} onAgain={onAgain} onAction={onAction} {...jobs} />
  );

  const hasStructuredList = turns.some(t => t.blocks.some(b => b.type === "rows" || (b.type === "next" && b.style === "foot")));

  if (hasStructuredList && turns.length === 1) {
    const turn = turns[0];
    const firstSentenceIdx = turn.blocks.findIndex(b => b.type === "sentence");
    const introSentence = firstSentenceIdx >= 0 ? turn.blocks[firstSentenceIdx] : null;
    const afterBlocks = turn.blocks.filter((_, i) => i !== firstSentenceIdx);

    return (
      <>
        <div className="mira-cv">
          {turn.question && <p className="mira-me">{turn.question}</p>}
          {showWords && introSentence?.type === "sentence" && (
            <p className="mira-mi">
              <TalkText text={introSentence.text} />
            </p>
          )}
        </div>
        {afterBlocks.map((block, i) => {
          if (!isWords(block)) return data(block, i);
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
                      onClick={() => onAction?.(item.do, item.label)}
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
        const dataBlocks = turn.blocks.filter(b => !isWords(b));
        const wordBlocks = showWords ? turn.blocks.filter(isWords) : [];
        const ordered = [...dataBlocks, ...wordBlocks];
        return (
          <Fragment key={turn.id || tIndex}>
            {turn.question && <p className="mira-me">{turn.question}</p>}
            {ordered.map((block, bIndex) => {
              if (!isWords(block)) return data(block, bIndex);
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
