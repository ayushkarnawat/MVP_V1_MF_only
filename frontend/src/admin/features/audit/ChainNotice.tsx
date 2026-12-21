import type { ChainReport } from "./auditApi";
import { auditCopy } from "./auditCopy";

interface ChainNoticeProps {
  chain: ChainReport | null;
}

export function ChainNotice({ chain }: ChainNoticeProps) {
  if (!chain || chain.ok || chain.first_bad_id === null) return null;

  return (
    <div data-testid="mf-ad-audit-chain-notice" role="alert" className="mf-ad-audit-ban">
      <svg
        viewBox="0 0 24 24"
        width="16"
        height="16"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M12 3 2 20h20z" />
        <path d="M12 10v4M12 17h.01" />
      </svg>
      <span>{auditCopy.NEW_chainBroken(chain.first_bad_id)}</span>
    </div>
  );
}
