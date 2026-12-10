import { assetsSharedCopy } from "./assetsSharedCopy";
import type { SourceBadgeProps } from "./SourceBadge.props";

export function SourceBadge({ source }: SourceBadgeProps) {
  const outlined = source === "ready_reckoner" || source === "index_estimate" || source === "index_estimate_accepted";
  const tone = outlined ? "bg-transparent text-[var(--ui-text-muted)] ring-1 ring-inset ring-[var(--ui-border)]"
    : source === "valuation_report" ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
    : source === "broker" ? "bg-[var(--warn-bg)] text-[var(--warn-text)]"
    : "bg-[var(--ui-card)] text-[var(--ui-text-muted)]";
  return <span data-testid="gx-source-badge" data-variant={outlined ? "outlined" : "filled"} className={"badge inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 font-heading text-xs font-bold " + tone}>{assetsSharedCopy.source[source]}</span>;
}
