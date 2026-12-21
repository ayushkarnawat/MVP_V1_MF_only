import { DEBT_PEER_COPY } from "../fundCopy";
import type { PeerMedianOut } from "../types";

export interface DebtPeerLegendProps {
  peerMedian: PeerMedianOut;
}

export function DebtPeerLegend({ peerMedian }: DebtPeerLegendProps) {
  if (peerMedian.state !== "ok" && peerMedian.state !== "small") {
    return null;
  }

  return (
    <li
      data-testid="debt-peer-legend"
      className="inline-flex flex-wrap items-center gap-2 rounded-full border border-[var(--ui-divider)] bg-[var(--ui-elevated)] px-3 py-1.5 text-xs text-[var(--ui-text)]"
    >
      <i
        aria-hidden="true"
        style={{ borderTop: "2px dashed var(--c3)" }}
        className="inline-block w-3 shrink-0"
      />
      <span>{peerMedian.label}</span>
      <span className="inline-flex items-center rounded-full border border-[var(--ui-divider)] bg-[var(--ui-card)] px-2 py-0.5 text-[11px] font-semibold text-[var(--ui-text-muted)]">
        {DEBT_PEER_COPY.notAnIndex}
      </span>
      {peerMedian.state === "small" ? (
        <span
          data-testid="debt-peer-small-chip"
          className="inline-flex items-center rounded-full bg-[var(--warn-bg)] px-2 py-0.5 text-[11px] font-semibold text-[var(--warn-text)]"
        >
          {DEBT_PEER_COPY.smallGroup}
        </span>
      ) : null}
    </li>
  );
}
