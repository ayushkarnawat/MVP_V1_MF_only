import { type Again, Chart } from "./blocks/Chart";
import { Figure } from "./blocks/Figure";
import { Missing } from "./blocks/Missing";
import { NextRow } from "./blocks/NextRow";
import { Quote } from "./blocks/Quote";
import { Rows } from "./blocks/Rows";
import { Sentence } from "./blocks/Sentence";
import { isMemoryRow, KnowsAboutYou, type SendReact } from "./KnowsAboutYou";
import { JobCard } from "./jobs/JobCard";
import { CheckTable } from "./pictures/CheckTable";
import type { Block, Do, Job, Lang } from "./types";

export interface AnswerBlocksProps {
  blocks: Block[];
  bare?: boolean;
  staticMode?: boolean;
  onAction?: (d: Do, label?: string) => void;
  busy?: boolean;
  onAgain?: (again: Again) => void;
  language?: Lang;
  onReact?: SendReact;
  onChangeMemory?: (id: string, text: string) => Promise<boolean>;
  jobs?: Record<string, Job>;
  readOnDeviceJobs?: Record<string, boolean>;
  onJobUpdate?: (job: Job) => void;
  onJobDone?: (job: Job) => void;
  onJobUndone?: (job: Job) => void;
  onConfirmTableCell?: (blockIndex: number, rowIndex: number, cellIndex: number, newValue: string) => boolean | void | Promise<boolean | void>;
  isActionDisabled?: (d: Do) => boolean;
}

/** A sentence under a list of figures stands a little apart (12 or 14 px in the approved screens, so 13). */
const afterRows = (before?: Block) =>
  before?.type === "rows" && (before.style === "facts" || before.style === "lines" || before.style === "bars");

export function AnswerBlocks({
  blocks,
  bare = false,
  staticMode = false,
  onAction,
  busy,
  onAgain,
  language,
  onReact,
  onChangeMemory,
  jobs,
  readOnDeviceJobs,
  onJobUpdate,
  onJobDone,
  onJobUndone,
  onConfirmTableCell,
  isActionDisabled,
}: AnswerBlocksProps) {
  const items = blocks.map((block, index) => {
    const prev = blocks[index - 1];
    switch (block.type) {
      case "sentence": {
        const bareStyle =
          bare && block.small
            ? index === 0
              ? { margin: 0 }
              : prev?.type === "chart"
                ? { marginTop: 14 }
                : undefined
            : undefined;
        return (
          <Sentence
            key={index}
            text={block.text}
            small={block.small}
            apart={afterRows(prev)}
            style={bareStyle}
          />
        );
      }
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
        if (onReact && onChangeMemory && block.style === "cards" && block.rows.some(isMemoryRow)) {
          return <KnowsAboutYou key={index} rows={block.rows} language={language} onReact={onReact} onChange={onChangeMemory} />;
        }
        if (block.style === "table" && onConfirmTableCell && !staticMode) {
          return (
            <CheckTable
              key={index}
              head={block.head}
              rows={block.rows}
              language={language}
              onConfirmCell={(rowIndex, cellIndex, newValue) => onConfirmTableCell(index, rowIndex, cellIndex, newValue)}
            />
          );
        }
        return (
          <Rows
            key={index}
            style={block.style}
            head={block.head}
            rows={block.rows}
            staticMode={staticMode}
            onAction={onAction}
            cardMarginTop={
              bare && block.style === "cards" && prev?.type === "rows" && prev.style === "checks"
                ? 14
                : undefined
            }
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
            busy={busy}
            onAgain={onAgain}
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
      case "action": {
        const liveJob = jobs?.[block.job.id] ?? block.job;
        return (
          <JobCard
            key={liveJob.id}
            job={liveJob}
            language={language}
            staticMode={staticMode}
            readOnDevice={Boolean(readOnDeviceJobs?.[liveJob.id])}
            onUpdate={onJobUpdate}
            onDone={onJobDone}
            onUndone={onJobUndone}
            onAction={onAction}
          />
        );
      }
      case "next":
        return (
          <NextRow
            key={index}
            style={block.style}
            check={block.check}
            items={block.items}
            staticMode={staticMode}
            onAction={onAction}
            isActionDisabled={isActionDisabled}
          />
        );
      default:
        // A kind this version does not know yet.
        return <p key={index}>{(block as Block).plain}</p>;
    }
  });

  return bare ? <>{items}</> : <div className="mira-aa">{items}</div>;
}
