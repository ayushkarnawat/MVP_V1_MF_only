import { Building2, Coins, FileText, Upload } from "lucide-react";
import { Link } from "react-router";
import { assetsSharedCopy } from "../features/assets-shared/assetsSharedCopy";
import { assetsShellCopy } from "../features/assets-shared/assetsShellCopy";
import { goldCopy } from "../features/gold/goldCopy";
import { realEstateCopy } from "../features/real-estate/realEstateCopy";
import { paths } from "./nav/paths";

export interface AddDataMenuItemsProps {
  memberId?: string;
}

const ITEM_CLASS =
  "flex items-center gap-2.5 rounded-[var(--radius-md)] px-3 py-2 font-body text-[13px] font-semibold";

export function AddDataMenuItems({ memberId }: AddDataMenuItemsProps) {
  const suffix = memberId ? `?member=${encodeURIComponent(memberId)}` : "";

  return (
    <>
      <li>
        <Link
          to={paths.import(memberId)}
          className={`${ITEM_CLASS} text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]`}
        >
          <Upload size={16} aria-hidden="true" />
          <span>{assetsShellCopy.menu.mutualFundStatement}</span>
        </Link>
      </li>
      <li>
        <Link
          to={`${paths.gold()}/add${suffix}`}
          className={`${ITEM_CLASS} text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]`}
        >
          <Coins size={16} aria-hidden="true" />
          <span>{goldCopy.add}</span>
        </Link>
      </li>
      <li>
        <Link
          to={`${paths.realEstate()}/add${suffix}`}
          className={`${ITEM_CLASS} text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]`}
        >
          <Building2 size={16} aria-hidden="true" />
          <span>{realEstateCopy.add}</span>
        </Link>
      </li>
      <li>
        <div
          aria-disabled="true"
          className={`${ITEM_CLASS} cursor-not-allowed text-[var(--ui-disabled-text)]`}
        >
          <FileText size={16} aria-hidden="true" />
          <span>{assetsShellCopy.menu.dematStatement}</span>
          <span className="ml-auto rounded-full bg-[var(--ui-card)] px-[var(--space-2)] py-0.5 text-[10px] font-semibold text-[var(--ui-text-muted)]">
            {assetsSharedCopy.soon}
          </span>
        </div>
      </li>
    </>
  );
}
