import { Check } from "lucide-react";
import type { HouseholdMember } from "@/features/auth/types";
import { addMemberCopy } from "./addMemberCopy";

export interface NewPersonStepBarProps {
  member: HouseholdMember;
  onSkip: () => void;
}

function firstNameFor(name: string): string {
  return name.trim().split(/\s+/)[0] || name;
}

function relationshipLabelFor(member: HouseholdMember): string {
  if (member.relationship === "other") {
    return member.relationship_other_label?.trim() || "Other";
  }
  if (member.relationship === "self") return "Self";
  const match = addMemberCopy.relationships.find(rel => rel.value === member.relationship);
  return match?.label ?? "Member";
}

export function NewPersonStepBar({ member, onSkip }: NewPersonStepBarProps) {
  const first = firstNameFor(member.name);
  const relationship = relationshipLabelFor(member);

  return (
    <div className="flex flex-col gap-2 py-1">
      <div className="flex items-center gap-1.5" data-testid="mf-am-steps">
        <span
          className="inline-flex items-center gap-2 text-[13px] font-semibold leading-[1.45] text-[var(--shell-text-secondary)]"
          data-testid="mf-am-step"
          data-state="done"
        >
          <i className="grid h-6 w-6 place-items-center rounded-full border-[1.5px] border-[var(--pos-bg)] bg-[var(--pos-bg)] not-italic text-[var(--pos-text)]">
            <Check size={12} aria-hidden="true" />
          </i>
          <span>{addMemberCopy.steps[0]}</span>
        </span>
        <span aria-hidden="true" className="w-6 border-t-[1.5px] border-[var(--shell-border-input)]" />
        <span
          className="inline-flex items-center gap-2 text-[13px] font-semibold leading-[1.45] text-[var(--shell-text-secondary)]"
          data-testid="mf-am-step"
          data-state="done"
        >
          <i className="grid h-6 w-6 place-items-center rounded-full border-[1.5px] border-[var(--pos-bg)] bg-[var(--pos-bg)] not-italic text-[var(--pos-text)]">
            <Check size={12} aria-hidden="true" />
          </i>
          <span>{addMemberCopy.steps[1]}</span>
        </span>
        <span aria-hidden="true" className="w-6 border-t-[1.5px] border-[var(--shell-border-input)]" />
        <span
          className="inline-flex items-center gap-2 text-[13px] font-semibold leading-[1.45] text-[var(--shell-text)]"
          data-testid="mf-am-step"
          data-state="current"
        >
          <i className="grid h-6 w-6 place-items-center rounded-full border-[1.5px] border-[var(--shell-accent)] bg-[var(--shell-accent)] text-xs not-italic text-white">
            3
          </i>
          <span>{addMemberCopy.steps[2]}</span>
        </span>
      </div>

      <div>
        <h2 className="font-display text-base font-semibold leading-tight text-[var(--shell-text)]">
          {addMemberCopy.carryOnTitle(first)}
        </h2>
        <p className="mt-1 text-xs text-[var(--shell-text-secondary)]">
          {addMemberCopy.carryOnDetail(member.name, relationship)}
        </p>
      </div>

      <div className="flex items-center justify-between gap-3">
        <span className="text-xs text-[var(--shell-text-secondary)]">
          {addMemberCopy.skipDetail(first)}
        </span>
        <button
          type="button"
          className="inline-flex h-10 items-center justify-center rounded-[10px] px-4 text-sm font-semibold text-[var(--shell-text-body)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
          data-testid="mf-am-skip"
          data-clickable=""
          data-effect="navigate"
          onClick={onSkip}
        >
          {addMemberCopy.skip}
        </button>
      </div>
    </div>
  );
}
