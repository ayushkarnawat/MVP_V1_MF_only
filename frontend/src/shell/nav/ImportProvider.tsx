import type { ReactNode } from "react";
import { createContext, useEffect, useState } from "react";
import type { Dispatch, SetStateAction } from "react";
import { useLocation, useNavigate } from "react-router";
import { User } from "lucide-react";
import { AddMemberDialog } from "@/components/members/AddMemberDialog";
import { NewPersonStepBar } from "@/components/members/NewPersonStepBar";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { createHouseholdMember } from "@/features/auth/api";
import { useAuth } from "@/features/auth/AuthContext";
import type { HouseholdMember } from "@/features/auth/types";
import { ImportFlow } from "../../features/import/ImportFlow";
import type { ImportNotice, ImportOutcome } from "../../features/import/importNotice";
import { flagEnabled } from "@/lib/featureFlags";
import { ImportContext, useScope } from "../scope/ScopeContext";
import { MemberPickerDialog } from "./MemberPickerDialog";
import { importDoneTarget } from "./importDoneTarget";
import { paths } from "./paths";

// oxlint-disable-next-line react/only-export-components -- Shared slot connects the route to its existing focus header.
export const ImportHeaderContext = createContext<{ memberChip: ReactNode; setMemberChip: Dispatch<SetStateAction<ReactNode>> } | null>(null);

const firstNameFor = (name: string) => name.trim().split(/\s+/)[0] || name;

export function ImportProvider({ children }: { children: ReactNode }) {
  const [memberChip, setMemberChip] = useState<ReactNode>(null);
  const location = useLocation();
  const navigate = useNavigate();
  const { viewMode, memberId, members, refreshMembers, setMember, setAggregate } = useScope();
  const { me } = useAuth();
  const [picking, setPicking] = useState(false);
  const [addingPerson, setAddingPerson] = useState(false);
  const [carryOnMember, setCarryOnMember] = useState<HouseholdMember | null>(null);
  const [overlayChoice, setOverlayChoice] = useState<string | null>(null);
  // The picker belongs to the family view; any change of view or member closes it.
  useEffect(() => { setPicking(false); setAddingPerson(false); }, [viewMode, memberId]);
  const go = (target?: string, opts?: { newPerson?: boolean }) => {
    // Clear any notice left on the current entry before pushing the overlay state, so a stale
    // notice from an earlier import can never resurface via Back once a later one supersedes it.
    setOverlayChoice(null);
    void navigate({ pathname: location.pathname, search: location.search, hash: location.hash }, { replace: true, state: null });
    void navigate(
      { pathname: location.pathname, search: location.search, hash: location.hash },
      {
        state: {
          importOverlay: true,
          importMemberId: target ?? null,
          ...(opts?.newPerson ? { newPerson: true } : {}),
        },
      },
    );
  };
  const openImport = (explicitMemberId?: string) => {
    const target = explicitMemberId || (viewMode === "member" ? memberId ?? undefined : undefined);
    if (!target && viewMode === "aggregate" && members.length >= 2) { setPicking(true); return; }
    go(target);
  };

  const overlayState =
    location.pathname !== "/import" &&
    typeof location.state === "object" &&
    location.state !== null &&
    "importOverlay" in location.state &&
    location.state.importOverlay === true
      ? (location.state as { importOverlay: true; importMemberId?: string | null; newPerson?: boolean })
      : null;
  const overlayOpen = overlayState !== null;
  const requestedOverlayMember =
    overlayState?.importMemberId &&
    (members.length === 0 || members.some(member => member.id === overlayState.importMemberId))
      ? overlayState.importMemberId
      : null;
  const activeOverlayMemberId = requestedOverlayMember || overlayChoice || memberId || members[0]?.id || null;
  const overlayMemberName = members.find(member => member.id === activeOverlayMemberId)?.name;

  const closeOverlay = () => {
    if (location.key !== "default") {
      void navigate(-1);
    } else {
      void navigate({ pathname: location.pathname, search: location.search, hash: location.hash }, { replace: true, state: null });
    }
  };

  const handleOverlayDone = async (notice?: ImportNotice, outcome?: ImportOutcome) => {
    const fresh = await Promise.resolve().then(() => refreshMembers()).catch(() => null);
    if (Array.isArray(fresh)) {
      const targetId = outcome?.landOnPersonId;
      if (targetId && fresh.some(member => member.id === targetId)) {
        setMember(targetId);
      } else if (viewMode === "member" && fresh.length > members.length) {
        setAggregate();
      }
    }
    void navigate(
      importDoneTarget(location.pathname),
      { replace: true, state: { importNotice: notice ?? null, importNoticeUser: me?.user_id ?? null } },
    );
  };

  const isCarryOnImport =
    (location.pathname === "/import" || overlayOpen) &&
    typeof location.state === "object" &&
    location.state !== null &&
    "newPerson" in location.state &&
    location.state.newPerson === true;
  const targetMemberId = new URLSearchParams(location.search).get("member") ?? (overlayOpen ? activeOverlayMemberId : null);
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
          go(created.id, { newPerson: true });
        }}
        onAddStatement={() => {}}
        onLater={() => setAddingPerson(false)}
        onClose={() => setAddingPerson(false)}
      />
      <Dialog open={overlayOpen} onOpenChange={open => { if (!open) closeOverlay(); }}>
        <DialogContent
          data-testid="qf-nav-import-overlay"
          className="max-h-[90vh] max-w-3xl overflow-y-auto"
        >
          <DialogHeader className="flex flex-row items-center justify-between gap-3">
            <DialogTitle>Add data</DialogTitle>
            {overlayOpen && stepBar ? stepBar : !requestedOverlayMember && viewMode === "aggregate" && members.length > 0 ? (
              <Select value={activeOverlayMemberId ?? undefined} onValueChange={setOverlayChoice}>
                <SelectTrigger
                  className="h-8 w-auto min-w-[160px] gap-1.5 rounded-full border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-1 text-xs font-medium text-[var(--color-text-secondary)] [&>span]:line-clamp-1"
                  aria-label="Select family member to import for"
                >
                  <User className="h-3.5 w-3.5 flex-shrink-0 text-[var(--color-accent)]" />
                  <SelectValue placeholder="Select member" />
                </SelectTrigger>
                <SelectContent>
                  {members.map(member => (
                    <SelectItem key={member.id} value={member.id}>{member.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            ) : overlayMemberName ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-1 text-xs font-medium text-[var(--color-text-secondary)]">
                <User className="h-3.5 w-3.5 text-[var(--color-accent)]" />
                <span>Importing for <strong className="font-semibold text-[var(--color-ink)]">{overlayMemberName}</strong></span>
              </span>
            ) : null}
          </DialogHeader>
          {activeOverlayMemberId && (
            <ImportFlow
              key={activeOverlayMemberId}
              householdMemberId={activeOverlayMemberId}
              onDone={(notice, outcome) => {
                void handleOverlayDone(notice, outcome);
              }}
            />
          )}
        </DialogContent>
      </Dialog>
    </ImportContext.Provider>
  );
}
