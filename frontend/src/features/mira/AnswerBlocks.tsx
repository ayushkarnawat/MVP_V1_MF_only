import { Chart } from "./blocks/Chart";
import { Figure } from "./blocks/Figure";
import { Missing } from "./blocks/Missing";
import { NextRow } from "./blocks/NextRow";
import { Quote } from "./blocks/Quote";
import { Rows } from "./blocks/Rows";
import { Sentence } from "./blocks/Sentence";
import type { Block, Do } from "./types";

export interface AnswerBlocksProps {
  blocks: Block[];
  staticMode?: boolean;
  onAction?: (d: Do) => void;
  onTabChange?: (key: string) => void;
  onSliderChange?: (key: string, value: string) => void;
}

/** A sentence under a list of figures stands a little apart (12 or 14 px in the approved screens, so 13). */
const afterRows = (before?: Block) =>
  before?.type === "rows" && (before.style === "facts" || before.style === "lines" || before.style === "bars");

export function AnswerBlocks({
  blocks,
  staticMode = false,
  onAction,
  onTabChange,
  onSliderChange,
}: AnswerBlocksProps) {
  return (
    <div className="mira-aa">
      {blocks.map((block, index) => {
        switch (block.type) {
          case "sentence":
            return <Sentence key={index} text={block.text} small={block.small} apart={afterRows(blocks[index - 1])} />;
          case "figure":
            return (
              <Figure
                key={index}
                value={block.value}
                tone={block.tone}
                caption={block.caption}
              />
            );
          case "rows":
            return (
              <Rows
                key={index}
                style={block.style}
                head={block.head}
                rows={block.rows}
                staticMode={staticMode}
                onAction={onAction}
              />
            );
          case "chart":
            return (
              <Chart
                key={index}
                chart={block.chart}
                points={block.points}
                plain={block.plain}
                tabs={block.tabs}
                sliders={block.sliders}
                staticMode={staticMode}
                onTabChange={onTabChange}
                onSliderChange={onSliderChange}
              />
            );
          case "quote":
            return (
              <Quote
                key={index}
                kind={block.kind}
                text={block.text}
                small={block.small}
                rows={block.rows}
              />
            );
          case "missing":
            return (
              <Missing
                key={index}
                title={block.title}
                text={block.text}
                action={block.action}
                onAction={onAction}
              />
            );
          case "next":
            return (
              <NextRow
                key={index}
                style={block.style}
                check={block.check}
                items={block.items}
                staticMode={staticMode}
                onAction={onAction}
              />
            );
          default:
            return <p key={index}>{block.plain}</p>;
        }
      })}
    </div>
  );
}
