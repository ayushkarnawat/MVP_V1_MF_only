import { FileText, Link2, Upload } from "lucide-react";
import { addMemberCopy } from "@/components/members/addMemberCopy";
import type { HouseholdMember } from "@/features/auth/types";

export interface NoStatementsCardProps {
  member: HouseholdMember;
  firstName: string;
  days: number;
  flagOn: boolean;
  onAdd: () => void;
  onFetch?: () => void;
  onRemind: () => void;
}

export function NoStatementsCard({
  member,
  firstName,
  days,
  flagOn,
  onAdd,
  onFetch,
  onRemind,
}: NoStatementsCardProps) {
  const isDay7Plus = days >= 7;
  const title = isDay7Plus
    ? addMemberCopy.noStatementsDay7Title(firstName, days)
    : addMemberCopy.noStatementsTitle(firstName);
  const body = isDay7Plus
    ? addMemberCopy.noStatementsDay7Body
    : addMemberCopy.noStatementsBody;
  const note = isDay7Plus
    ? addMemberCopy.noStatementsDay7Note
    : addMemberCopy.noStatementsNote(firstName);

  return (
    <section
      data-testid="mf-am-card"
      data-member-id={member.id}
      className="rounded-[14px] border-[1.5px] border-[var(--warn)] bg-[var(--warn-bg)] p-5 shadow-sm"
    >
      <div className="flex items-start gap-3.5">
        <span
          aria-hidden="true"
          className="grid h-11 w-11 shrink-0 place-items-center rounded-[12px] bg-[var(--warn-bg)] text-[var(--warn-text)]"
        >
          <FileText size={20} />
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="font-heading text-[15px] font-semibold leading-[1.3] text-[var(--ui-text)]">
            {title}
          </h3>
          <p className="mt-1 text-[12.5px] text-[var(--shell-text-body)]">{body}</p>
          <div className="mt-3.5 flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              data-testid="mf-am-card-add"
              data-clickable=""
              data-effect="navigate"
              onClick={onAdd}
              className="inline-flex h-10 items-center justify-center gap-[7px] whitespace-nowrap rounded-[10px] border border-[var(--shell-accent)] bg-[var(--shell-accent)] px-4 font-heading text-sm font-semibold text-[var(--ui-tooltip-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
            >
              <Upload size={15} aria-hidden="true" />
              <span>{addMemberCopy.addStatement(firstName)}</span>
            </button>
            {flagOn ? (
              <button
                type="button"
                data-testid="mf-am-card-mfc"
                data-clickable=""
                data-effect="open"
                onClick={onFetch}
                className="inline-flex h-10 items-center justify-center gap-[7px] whitespace-nowrap rounded-[10px] border border-[var(--info-border)] bg-[var(--ui-elevated)] px-4 font-heading text-sm font-semibold text-[var(--info-text)] hover:bg-[var(--info-bg)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
              >
                <Link2 size={15} aria-hidden="true" />
                <span>{addMemberCopy.fetchMfCentral}</span>
              </button>
            ) : null}
            <button
              type="button"
              data-testid="mf-am-card-remind"
              data-clickable=""
              data-effect="close"
              onClick={onRemind}
              className="inline-flex h-10 items-center justify-center gap-[7px] whitespace-nowrap rounded-[10px] border border-transparent bg-transparent px-4 font-heading text-sm font-semibold text-[var(--shell-text-body)] hover:bg-[var(--ui-row-hover)] hover:text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
            >
              {addMemberCopy.remind}
            </button>
          </div>
        </div>
      </div>
      <p
        data-testid="mf-am-card-note"
        className="mt-3 border-t border-[var(--warn)] pt-2.5 text-[11.5px] text-[var(--ui-text-muted)]"
      >
        {note}
      </p>
    </section>
  );
}
