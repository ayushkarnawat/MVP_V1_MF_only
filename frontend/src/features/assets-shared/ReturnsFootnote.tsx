import { Info } from "lucide-react";
import { formatCompactRupees } from "../../lib/format";
import { assetsSharedCopy } from "./assetsSharedCopy";
import type { ReturnsFootnoteProps } from "./ReturnsFootnote.props";

export function ReturnsFootnote({ count, value, onAddCost }: ReturnsFootnoteProps) {
  if (count <= 0) return null;
  const amount = formatCompactRupees(value).replace(/\.00(?= [LC])/, "");
  const text = assetsSharedCopy.todoCopy.returnsExclude.replace("{count}", String(count))
    .replace("{holdings}", count === 1 ? assetsSharedCopy.holding : assetsSharedCopy.holdings).replace("{value}", amount);
  return <div data-testid="gx-returns-footnote" className="banner i mb-4 flex items-start gap-2.5 rounded-md bg-[var(--info-bg)] p-3 text-[length:var(--type-caption-size)] text-[var(--info-text)]">
    <Info aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
    <span><b>{text}</b>{assetsSharedCopy.todoCopy.returnsExplanation}</span>
    {onAddCost && <button type="button" onClick={onAddCost} className="ml-auto shrink-0 whitespace-nowrap font-bold underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]">{assetsSharedCopy.addCost}</button>}
  </div>;
}
