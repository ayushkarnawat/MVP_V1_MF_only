import { User } from "lucide-react";
import { WHAT_IF_COPY } from "./whatIfCopy";
import type { PickMemberProps } from "./whatIfTypes";

export function PickMember({ members, onPickMember }: PickMemberProps) {
  return (
    <div data-testid="mf-wi-pick-member" className="wi-cd">
      <h2 className="wi-h3">{WHAT_IF_COPY.pickMember}</h2>
      <p className="wi-sm wi-mu" style={{ marginTop: 6, marginBottom: 0 }}>
        {WHAT_IF_COPY.memberLine}
      </p>
      <div className="wi-pick-list">
        {members.map(member => (
          <button
            key={member.id}
            type="button"
            data-clickable=""
            data-effect="select"
            aria-pressed="false"
            className="wi-pick-btn"
            onClick={() => onPickMember(member.id)}
          >
            <span className="wi-chip wi-k-i">
              <User size={12} aria-hidden="true" />
              {member.name}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
