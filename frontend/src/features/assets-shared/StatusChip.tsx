import { assetsSharedCopy } from "./assetsSharedCopy";
import type { StatusChipProps } from "./StatusChip.props";

export function StatusChip({ kind }: StatusChipProps) {
  return <span data-testid="gx-status-chip" className="badge o inline-flex items-center whitespace-nowrap rounded-full bg-transparent px-2.5 py-0.5 font-heading text-xs font-bold text-[var(--ui-text-muted)] ring-1 ring-inset ring-[var(--ui-border)]">{assetsSharedCopy.status[kind]}</span>;
}
