import { User } from "lucide-react";
import { WHAT_IF_COPY } from "./whatIfCopy";

export interface MemberChipProps {
  member: { id: string; name: string };
}

export function MemberChip({ member }: MemberChipProps) {
  return (
    <div data-testid="mf-wi-member-chip" className="wi-member-line">
      <span className="wi-chip wi-k-i">
        <User size={12} aria-hidden="true" />
        {member.name}
      </span>
      <span className="wi-mu">{WHAT_IF_COPY.memberLine}</span>
    </div>
  );
}
