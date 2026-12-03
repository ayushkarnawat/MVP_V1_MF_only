import type { ReactNode } from "react";
import { createContext, useEffect, useState } from "react";
import type { Dispatch, SetStateAction } from "react";
import { useLocation, useNavigate } from "react-router";
import { AddMemberDialog } from "@/components/members/AddMemberDialog";
import { NewPersonStepBar } from "@/components/members/NewPersonStepBar";
import { createHouseholdMember } from "@/features/auth/api";
import { useAuth } from "@/features/auth/AuthContext";
import type { HouseholdMember } from "@/features/auth/types";
import { flagEnabled } from "@/lib/featureFlags";
import { ImportContext, useScope } from "../scope/ScopeContext";
import { MemberPickerDialog } from "./MemberPickerDialog";
import { paths } from "./paths";

// oxlint-disable-next-line react/only-export-components -- Shared slot connects the route to its existing focus header.
export const ImportHeaderContext = createContext<{ memberChip: ReactNode; setMemberChip: Dispatch<SetStateAction<ReactNode>> } | null>(null);

const firstNameFor = (name: string) => name.trim().split(/\s+/)[0] || name;

export function ImportProvider({ children }: { children: ReactNode }) {
  const [memberChip, setMemberChip] = useState<ReactNode>(null);
  const location = useLocation();
  const navigate = useNavigate();
  const { viewMode, memberId, members, refreshMembers } = useScope();
  const { me } = useAuth();
  const [picking, setPicking] = useState(false);
  const [addingPerson, setAddingPerson] = useState(false);
  const [carryOnMember, setCarryOnMember] = useState<HouseholdMember | null>(null);
  // The picker belongs to the family view; any change of view or member closes it.
  useEffect(() => { setPicking(false); setAddingPerson(false); }, [viewMode, memberId]);
  const go = (target?: string) => {
    // Clear any notice left on the current entry before pushing the import route, so a stale
    // notice from an earlier import can never resurface via Back once a later one supersedes it.
    void navigate({ pathname: location.pathname, search: location.search, hash: location.hash }, { replace: true, state: null });
    void navigate(paths.import(target), { state: { origin: location.pathname } });
  };
  const openImport = (explicitMemberId?: string) => {
    const target = explicitMemberId || (viewMode === "member" ? memberId ?? undefined : undefined);
    if (!target && viewMode === "aggregate" && members.length >= 2) { setPicking(true); return; }
    go(target);
  };

  const isCarryOnImport =
    location.pathname === "/import" &&
    typeof location.state === "object" &&
    location.state !== null &&
    "newPerson" in location.state &&
    location.state.newPerson === true;
  const targetMemberId = new URLSearchParams(location.search).get("member");
  const scopeNewMember = targetMemberId ? members.find(member => member.id === targetMemberId)?.profile : undefined;
  const activeNewMember = scopeNewMember ?? (carryOnMember && (!targetMemberId || carryOnMember.id === targetMemberId) ? carryOnMember : null);
  const stepBar = isCarryOnImport && activeNewMember ? (
    <NewPersonStepBar
      member={activeNewMember}
      onSkip={() => {
        setCarryOnMember(null);
        void navigate(paths.profileFamily(), { replace: true, state: null });
      }}
    />
  ) : null;

  return (
    <ImportContext.Provider value={{ openImport }}>
      <ImportHeaderContext.Provider value={{ memberChip: stepBar ?? memberChip, setMemberChip }}>
        {children}
      </ImportHeaderContext.Provider>
      <MemberPickerDialog
        members={members}
        open={picking}
        onCancel={() => setPicking(false)}
        onContinue={id => { setPicking(false); go(id); }}
        onAddNewPerson={() => { setPicking(false); setAddingPerson(true); }}
      />
      <AddMemberDialog
        isOpen={addingPerson}
        existingNames={members.map(member => member.name)}
        mfCentralOn={flagEnabled(me ?? null, "mfcentral")}
        firstNameFor={firstNameFor}
        carryOn
        onCreate={async (name, relationship, otherLabel) => {
          const created = await createHouseholdMember(name, relationship, otherLabel);
          setCarryOnMember(created);
          await refreshMembers();
          return { id: created.id, name: created.name };
        }}
        onCreated={created => {
          setAddingPerson(false);
          void navigate({ pathname: location.pathname, search: location.search, hash: location.hash }, { replace: true, state: null });
          void navigate(paths.import(created.id), { state: { origin: location.pathname, newPerson: true } });
        }}
        onAddStatement={() => {}}
        onLater={() => setAddingPerson(false)}
        onClose={() => setAddingPerson(false)}
      />
    </ImportContext.Provider>
  );
}
