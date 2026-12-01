import { useEffect, useRef } from "react";
import type { ReactNode } from "react";
import { AddMemberDialog } from "@/components/members/AddMemberDialog";
import { MfCentralFetchDialog } from "@/components/members/MfCentralFetchDialog";
import { NewPersonStepBar } from "@/components/members/NewPersonStepBar";
import { setToken } from "@/features/auth/session";
import type { HouseholdMember, MeResponse } from "@/features/auth/types";
import { Greeting } from "@/features/home/sections/Greeting";
import type { SummaryResponse } from "@/features/home/types";
import { ImportFlow } from "@/features/import/ImportFlow";
import { NoStatementsCard } from "@/features/profile-v2/components/NoStatementsCard";
import {
  duplicateWarning,
  emptyDialog,
  filledDialog,
  successFlagOff,
} from "@/features/profile-v2/fixtures/addMember";
import { HISTORY_FIXTURE } from "@/features/profile-v2/fixtures/importHistory";
import { ME_FIXTURE } from "@/features/profile-v2/fixtures/me";
import { HOUSEHOLD_FIXTURE } from "@/features/profile-v2/fixtures/members";
import FamilyPage from "@/features/profile-v2/pages/FamilyPage";
import { invalidateApiCache } from "@/lib/apiClient";
import { MemberPickerDialog } from "@/shell/nav/MemberPickerDialog";
import type { ScopeMember } from "@/shell/scope/scopeTypes";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const firstNameFor = (name: string) => name.trim().split(/\s+/)[0] || name;

const ASHA_MEMBER: HouseholdMember = {
  created_at: new Date().toISOString(),
  has_statements: false,
  id: "m-asha",
  name: "Asha Sharma",
  relationship: "parent",
  relationship_other_label: null,
  origin: "manual",
  pan_masked: null,
  phone_number: null,
  email: null,
  name_from_statement: false,
  pan_conflict: null,
  pan_editable: true,
  profile_completion: 40,
  missing_fields: ["pan", "phone_number", "email"],
  removed_with_last_import: false,
};

const ARJUN_MEMBER: HouseholdMember = {
  ...ASHA_MEMBER,
  id: "m-arjun",
  name: "Arjun Sharma",
  relationship: "child",
};

const SHARMA_BASE: HouseholdMember[] = [
  {
    ...HOUSEHOLD_FIXTURE[0],
    id: "m-rahul",
    name: "Rahul Sharma",
    email: "rahul@example.in",
  },
  {
    ...HOUSEHOLD_FIXTURE[1],
    id: "m-priya",
    name: "Priya Sharma",
    pan_conflict: null,
  },
];

const PICKER_MEMBERS_BASE: ScopeMember[] = SHARMA_BASE.map((m) => ({
  id: m.id,
  name: m.name,
  isSelf: m.relationship === "self",
  profile: m,
}));

const PICKER_MEMBERS_WITH_ASHA: ScopeMember[] = [
  ...PICKER_MEMBERS_BASE,
  { id: ASHA_MEMBER.id, name: ASHA_MEMBER.name, isSelf: false, profile: ASHA_MEMBER },
];

type StubRoute = { match: (url: string, method: string) => boolean; body: unknown };

function FamilyFetchStub({
  me = ME_FIXTURE,
  members,
  children,
}: {
  me?: MeResponse;
  members: HouseholdMember[];
  children: ReactNode;
}) {
  const installed = useRef(false);
  if (!installed.current) {
    installed.current = true;
    invalidateApiCache();
    setToken("fidelity-token");
    try {
      for (const key of Object.keys(localStorage)) {
        if (key.includes("no_statements")) localStorage.removeItem(key);
      }
    } catch {
      // ignore storage access issues
    }
    const routes: StubRoute[] = [
      { match: (u, m) => m === "GET" && u.includes("/auth/me"), body: me },
      { match: (u, m) => m === "GET" && u.includes("/household-members"), body: members },
      { match: (u, m) => m === "GET" && u.includes("/imports/history"), body: HISTORY_FIXTURE },
    ];
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      const method = (init?.method ?? "GET").toUpperCase();
      const hit = routes.find((r) => r.match(url, method));
      return new Response(JSON.stringify(hit ? hit.body : {}), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };
  }
  return <>{children}</>;
}

function setNativeInputValue(el: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  setter?.call(el, value);
  el.dispatchEvent(new Event("input", { bubbles: true }));
}

function FilledAddMemberDialog() {
  useEffect(() => {
    const input = document.querySelector<HTMLInputElement>('[data-testid="mf-a-name"]');
    if (input) setNativeInputValue(input, filledDialog.name);
    const chip = document.querySelector<HTMLButtonElement>('[data-testid="mf-a-rel-chip"][data-value="child"]');
    chip?.click();
  }, []);

  return (
    <AddMemberDialog
      isOpen
      existingNames={filledDialog.existingNames}
      mfCentralOn={false}
      firstNameFor={firstNameFor}
      onCreate={async () => filledDialog.createdMember}
      onAddStatement={() => {}}
      onLater={() => {}}
      onClose={() => {}}
    />
  );
}

function ErrorsAddMemberDialog() {
  useEffect(() => {
    const input = document.querySelector<HTMLInputElement>('[data-testid="mf-a-name"]');
    if (input) setNativeInputValue(input, duplicateWarning.name);
    const chip = document.querySelector<HTMLButtonElement>('[data-testid="mf-a-rel-chip"][data-value="other"]');
    chip?.click();
    window.setTimeout(() => {
      document.querySelector<HTMLButtonElement>('[data-testid="mf-a-submit"]')?.click();
    }, 0);
  }, []);

  return (
    <AddMemberDialog
      isOpen
      existingNames={duplicateWarning.existingNames}
      mfCentralOn={false}
      firstNameFor={firstNameFor}
      onCreate={async () => duplicateWarning.createdMember}
      onAddStatement={() => {}}
      onLater={() => {}}
      onClose={() => {}}
    />
  );
}

function SuccessAddMemberDialog() {
  useEffect(() => {
    const input = document.querySelector<HTMLInputElement>('[data-testid="mf-a-name"]');
    if (input) setNativeInputValue(input, successFlagOff.name);
    const chip = document.querySelector<HTMLButtonElement>('[data-testid="mf-a-rel-chip"][data-value="parent"]');
    chip?.click();
    window.setTimeout(() => {
      document.querySelector<HTMLButtonElement>('[data-testid="mf-a-submit"]')?.click();
    }, 0);
  }, []);

  return (
    <AddMemberDialog
      isOpen
      existingNames={successFlagOff.existingNames}
      mfCentralOn={successFlagOff.mfCentralOn}
      firstNameFor={firstNameFor}
      onCreate={async () => successFlagOff.createdMember}
      onAddStatement={() => {}}
      onFetchMfCentral={() => {}}
      onLater={() => {}}
      onClose={() => {}}
    />
  );
}

function HomeChipOpen() {
  useEffect(() => {
    document.querySelector<HTMLButtonElement>('[data-testid="members-chip"]')?.click();
  }, []);

  const summary: SummaryResponse = {
    scope: "aggregate",
    member_id: null,
    nav_as_of: "2026-11-28",
    partial: false,
    missing_funds: [],
    computed_at: "2026-11-28T10:00:00Z",
    display_name: "Rahul",
    greeting: "morning",
    scope_label: "Family",
    change_amount: "24500.00",
    change_pct: "1.4",
    direction: "up",
    status_phrase: "up ₹24,500 (+1.4%)",
    since_label: "last month",
    since_date: "2026-10-28",
    top_contributor: "Alpha Equity",
    members_connected: 2,
    members_total: 3,
    data_line: "Data from 2 of 3 members",
    has_holdings: true,
    total_value: "1845000.00",
    members: [
      { id: "m-rahul", name: "Rahul Sharma", has_data: true },
      { id: "m-priya", name: "Priya Sharma", has_data: true },
      { id: "m-asha", name: "Asha Sharma", has_data: false },
    ],
  };

  return (
    <div className="p-6">
      <Greeting status="data" summary={summary} onImport={() => {}} />
    </div>
  );
}

export const cases: FidelityCase[] = [
  {
    id: "A/01",
    set: "A",
    state: 1,
    render: () =>
      withApp(
        <FamilyFetchStub members={SHARMA_BASE}>
          <FamilyPage />
        </FamilyFetchStub>,
        { path: "/profile/family" },
      ),
  },
  {
    id: "A/02",
    set: "A",
    state: 2,
    render: () =>
      withApp(
        <AddMemberDialog
          isOpen
          existingNames={emptyDialog.existingNames}
          mfCentralOn={false}
          firstNameFor={firstNameFor}
          onCreate={async () => emptyDialog.createdMember}
          onAddStatement={() => {}}
          onLater={() => {}}
          onClose={() => {}}
        />,
        { path: "/profile/family" },
      ),
  },
  {
    id: "A/03",
    set: "A",
    state: 3,
    render: () => withApp(<FilledAddMemberDialog />, { path: "/profile/family" }),
  },
  {
    id: "A/04",
    set: "A",
    state: 4,
    render: () => withApp(<ErrorsAddMemberDialog />, { path: "/profile/family" }),
  },
  {
    id: "A/05",
    set: "A",
    state: 5,
    render: () =>
      withApp(
        <FamilyFetchStub members={[...SHARMA_BASE, ARJUN_MEMBER]}>
          <FamilyPage />
        </FamilyFetchStub>,
        { path: "/profile/family" },
      ),
  },
  {
    id: "A/06",
    set: "A",
    state: 6,
    render: () =>
      withApp(
        <MemberPickerDialog
          members={PICKER_MEMBERS_BASE}
          open
          onCancel={() => {}}
          onContinue={() => {}}
          onAddNewPerson={() => {}}
        />,
        { path: "/profile/family" },
      ),
  },
  {
    id: "AM/01",
    set: "AM",
    state: 1,
    render: () => withApp(<SuccessAddMemberDialog />, { path: "/profile/family" }),
  },
  {
    id: "AM/02",
    set: "AM",
    state: 2,
    render: () =>
      withApp(
        <FamilyFetchStub members={[...SHARMA_BASE, ASHA_MEMBER]} me={{ ...ME_FIXTURE, flags: {} }}>
          <FamilyPage />
        </FamilyFetchStub>,
        { path: "/profile/family" },
      ),
  },
  {
    id: "AM/03",
    set: "AM",
    state: 3,
    render: () =>
      withApp(
        <FamilyFetchStub members={[...SHARMA_BASE, ASHA_MEMBER]} me={{ ...ME_FIXTURE, flags: { mfcentral: true } }}>
          <FamilyPage />
        </FamilyFetchStub>,
        { path: "/profile/family" },
      ),
  },
  {
    id: "AM/04",
    set: "AM",
    state: 4,
    render: () =>
      withApp(
        <FamilyFetchStub members={[...SHARMA_BASE, ASHA_MEMBER]}>
          <div className="p-6">
            <ImportFlow householdMemberId={ASHA_MEMBER.id} />
          </div>
        </FamilyFetchStub>,
        { path: `/import?member=${ASHA_MEMBER.id}` },
      ),
  },
  {
    id: "AM/05",
    set: "AM",
    state: 5,
    render: () =>
      withApp(
        <MfCentralFetchDialog
          member={ASHA_MEMBER}
          firstName="Asha"
          onClose={() => {}}
          onContinue={() => {}}
        />,
        { path: "/profile/family" },
      ),
  },
  {
    id: "AM/06",
    set: "AM",
    state: 6,
    render: () => withApp(<HomeChipOpen />, { path: "/home" }),
  },
  {
    id: "AM/07",
    set: "AM",
    state: 7,
    render: () =>
      withApp(
        <MemberPickerDialog
          members={PICKER_MEMBERS_WITH_ASHA}
          open
          onCancel={() => {}}
          onContinue={() => {}}
          onAddNewPerson={() => {}}
        />,
        { path: "/profile/family" },
      ),
  },
  {
    id: "AM/08",
    set: "AM",
    state: 8,
    render: () =>
      withApp(
        <FamilyFetchStub members={[...SHARMA_BASE, ASHA_MEMBER]}>
          <div className="mx-auto max-w-3xl space-y-4 p-6">
            <NewPersonStepBar member={ASHA_MEMBER} onSkip={() => {}} />
            <ImportFlow householdMemberId={ASHA_MEMBER.id} />
          </div>
        </FamilyFetchStub>,
        { path: `/import?member=${ASHA_MEMBER.id}` },
      ),
  },
  {
    id: "AM/09",
    set: "AM",
    state: 9,
    render: () =>
      withApp(
        <div className="mx-auto max-w-3xl p-6">
          <NoStatementsCard
            member={ASHA_MEMBER}
            firstName="Asha"
            days={9}
            flagOn={false}
            onAdd={() => {}}
            onRemind={() => {}}
          />
        </div>,
        { path: "/profile/family" },
      ),
  },
];
