import { useEffect, useState } from "react";
import { ChevronRight, UserPlus } from "lucide-react";
import { addMemberCopy } from "@/components/members/addMemberCopy";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import type { ScopeMember } from "../scope/scopeTypes";

export interface MemberPickerDialogProps {
  members: ScopeMember[];
  open: boolean;
  onCancel: () => void;
  onContinue: (memberId: string) => void;
  onAddNewPerson?: () => void;
}

const RELATIONSHIPS = { self: "Self", spouse: "Spouse", parent: "Parent", child: "Child", sibling: "Sibling" } as const;

function relationshipOf(member: ScopeMember): string | null {
  const relationship = member.profile?.relationship;
  if (!relationship) return null;
  if (relationship === "other") return member.profile?.relationship_other_label || "Other";
  return RELATIONSHIPS[relationship];
}

const initials = (name: string) => name.trim().split(/\s+/).slice(0, 2).map(part => part[0]?.toUpperCase() ?? "").join("");

export function MemberPickerDialog({ members, open, onCancel, onContinue, onAddNewPerson }: MemberPickerDialogProps) {
  const [chosen, setChosen] = useState<string | null>(null);
  useEffect(() => { if (!open) setChosen(null); }, [open]);
  return (
    <Dialog open={open} onOpenChange={next => { if (!next) onCancel(); }}>
      <DialogContent>
        <DialogHeader><DialogTitle>Whose data are you adding?</DialogTitle></DialogHeader>
        <div role="radiogroup" aria-label="Family members" className="flex flex-col gap-2">
          {members.map(member => {
            const relationship = relationshipOf(member);
            const selected = chosen === member.id;
            return (
              <button key={member.id} type="button" role="radio" aria-checked={selected} data-clickable="" data-effect="select"
                onClick={() => setChosen(member.id)}
                className={`flex items-center gap-3 rounded-xl border px-3 py-2 text-left ${selected ? "border-[var(--pos)]" : "border-[var(--ui-divider)]"}`}>
                <span aria-hidden="true" className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-[var(--ui-card)] text-xs font-semibold">{initials(member.name)}</span>
                <span className="flex min-w-0 flex-1 flex-col">
                  <span className="text-sm font-semibold text-[var(--ui-text)]">{member.name}</span>
                  {relationship && (
                    <span className={`text-[11.5px] ${member.profile?.has_statements === false ? "text-[var(--warn-text)]" : "text-[var(--ui-text-muted)]"}`}>
                      {member.profile?.has_statements === false ? addMemberCopy.pickerNoStatements(relationship) : relationship}
                    </span>
                  )}
                </span>
                <ChevronRight size={16} aria-hidden="true" className="ml-auto shrink-0 text-[var(--ui-text-muted)]" />
              </button>
            );
          })}
        </div>
        <button
          type="button"
          data-clickable=""
          data-effect="open"
          onClick={() => onAddNewPerson?.()}
          className="flex items-center gap-3 rounded-xl border border-dashed border-[var(--pos)] bg-[var(--pos-bg)] px-3 py-2 text-left hover:opacity-90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)] motion-reduce:transition-none"
        >
          <span aria-hidden="true" className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-[var(--ui-elevated)] text-[var(--pos-text)]">
            <UserPlus size={16} />
          </span>
          <span className="flex flex-col">
            <span className="text-sm font-semibold text-[var(--pos-text)]">{addMemberCopy.newPerson}</span>
            <span className="text-xs text-[var(--ui-text-muted)]">{addMemberCopy.newPersonDetail}</span>
          </span>
        </button>
        <DialogFooter>
          <button type="button" data-clickable="" data-effect="close" onClick={onCancel} className="rounded-lg px-4 py-2 text-sm">Cancel</button>
          <button type="button" data-clickable="" data-effect="navigate" disabled={chosen === null} onClick={() => { if (chosen) onContinue(chosen); }}
            className="rounded-lg bg-[var(--pos)] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Continue</button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
