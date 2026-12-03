import { FreshnessBar } from "@/components/freshness/FreshnessBar";
import { ChangeSummaryDialog } from "@/components/mf/ChangeSummaryDialog";
import { setTokenOverride } from "@/features/auth/session";
import type { HouseholdMember } from "@/features/auth/types";
import { Greeting } from "@/features/home/sections/Greeting";
import type { SummaryResponse } from "@/features/home/types";
import { MutualFundsFrame } from "@/features/mutual-funds/frame/MutualFundsFrame";
import { NotificationsSettingsPanel } from "@/features/notifications/NotificationsSettingsPanel";
import { fxReminderMembers, fxSettings } from "@/features/notifications/fixtures";
import { ProfileFrame } from "@/features/profile-v2/ProfileFrame";
import { MemberCard } from "@/features/profile-v2/components/MemberCard";
import { invalidateApiCache } from "@/lib/apiClient";
import type { ChangeSummary, FreshnessResponse, FreshnessRow } from "@/lib/freshness/types";
import { FamilySelector } from "@/shell/layout/FamilySelector";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

const fxCurrentSummary: SummaryResponse = {
  scope: "aggregate",
  member_id: null,
  nav_as_of: "2026-11-30",
  partial: false,
  missing_funds: [],
  computed_at: "2026-11-30T10:42:00+05:30",
  display_name: "Asha",
  greeting: "evening",
  scope_label: "Your family portfolio",
  change_amount: "1200.00",
  change_pct: "0.23",
  direction: "up",
  status_phrase: "up ₹1,200 (0.23%)",
  since_label: "today",
  since_date: null,
  top_contributor: "Alpha Flexi Cap",
  top_contributor_scheme_id: "alpha-flexi",
  members_connected: 3,
  members_total: 3,
  data_line: "Data from 3 of 3 family members",
  has_holdings: true,
  total_value: "1840000.00",
  members: [
    { id: "rahul", name: "Rahul", has_data: true },
    { id: "priya", name: "Priya", has_data: true },
    { id: "asha", name: "Asha", has_data: true },
  ],
};

const fxRowRahulCas: FreshnessRow = {
  member_id: "rahul",
  name: "Rahul Mehta",
  relation: "Self",
  status: "up_to_date",
  days: 0,
  last_date: "2026-11-30",
  source: "cas",
  detail: "detailed",
  next_due: "2027-01-04",
  sources: [{ source: "cas", covered_to: "2026-11-30", detail: "detailed" }],
  last_route: "upload_cas",
  routes: ["upload_cas", "fetch_mfcentral"],
  note: null,
  wait_until: null,
  fetched_at: null,
  reminders_on: true,
};

const fxRowPriyaOutdated: FreshnessRow = {
  member_id: "priya",
  name: "Priya Mehta",
  relation: "Spouse",
  status: "outdated",
  days: 37,
  last_date: "2026-10-24",
  source: "cas",
  detail: "detailed",
  next_due: "2026-11-28",
  sources: [{ source: "cas", covered_to: "2026-10-24", detail: "detailed" }],
  last_route: "upload_cas",
  routes: ["upload_cas", "fetch_mfcentral"],
  note: null,
  wait_until: null,
  fetched_at: null,
  reminders_on: true,
};

const fxRowAshaCas: FreshnessRow = {
  member_id: "asha",
  name: "Asha Mehta",
  relation: "Parent",
  status: "up_to_date",
  days: 12,
  last_date: "2026-11-18",
  source: "cas",
  detail: "summary",
  next_due: "2026-12-23",
  sources: [{ source: "cas", covered_to: "2026-11-18", detail: "summary" }],
  last_route: "upload_cas",
  routes: ["upload_cas"],
  note: null,
  wait_until: null,
  fetched_at: null,
  reminders_on: true,
};

const fxRowRahulMfc: FreshnessRow = {
  ...fxRowRahulCas,
  days: 2,
  last_date: "2026-11-28",
  source: "mfcentral",
  detail: null,
  sources: [{ source: "mfcentral", covered_to: "2026-11-28", detail: null }],
  last_route: "fetch_mfcentral",
};

const fxRowPriyaMfcToday: FreshnessRow = {
  ...fxRowPriyaOutdated,
  status: "up_to_date",
  days: 0,
  last_date: "2026-11-30",
  source: "mfcentral",
  detail: null,
  sources: [{ source: "mfcentral", covered_to: "2026-11-30", detail: null }],
  last_route: "fetch_mfcentral",
  note: "wait_until",
  wait_until: "2026-12-03",
  fetched_at: "2026-11-30T09:15:00+05:30",
};

const fxRowRahulNotResponding: FreshnessRow = {
  ...fxRowRahulMfc,
  status: "outdated",
  days: 38,
  last_date: "2026-10-23",
  sources: [{ source: "mfcentral", covered_to: "2026-10-23", detail: null }],
  note: "not_responding",
};

const fxRowPriyaWaitUntil: FreshnessRow = {
  ...fxRowPriyaOutdated,
  status: "due_soon",
  days: 32,
  last_date: "2026-10-29",
  sources: [{ source: "cas", covered_to: "2026-10-29", detail: "detailed" }],
  note: "wait_until",
  wait_until: "2026-12-03",
};

const fxRowRahulBothSources: FreshnessRow = {
  ...fxRowRahulMfc,
  days: 2,
  last_date: "2026-11-28",
  sources: [
    { source: "mfcentral", covered_to: "2026-11-28", detail: null },
    { source: "cas", covered_to: "2026-10-31", detail: "detailed" },
  ],
};

const fxCasOutdatedRows: FreshnessRow[] = [fxRowRahulCas, fxRowPriyaOutdated, fxRowAshaCas];
const fxMfcOutdatedRows: FreshnessRow[] = [fxRowRahulMfc, fxRowPriyaOutdated, fxRowAshaCas];

const fxFreshnessCasOutdated: FreshnessResponse = {
  as_of: "2026-11-30",
  amber_days: 30,
  red_days: 35,
  mfc_live: false,
  rows: fxCasOutdatedRows,
};

const fxFreshnessMfcOutdated: FreshnessResponse = {
  as_of: "2026-11-30",
  amber_days: 30,
  red_days: 35,
  mfc_live: true,
  rows: fxMfcOutdatedRows,
};

const fxFamilyMembers: HouseholdMember[] = [
  {
    id: "rahul",
    name: "Rahul Mehta",
    relationship: "self",
    relationship_other_label: null,
    origin: "manual",
    pan_masked: "AB•••1234F",
    phone_number: "+91 98201 11223",
    email: "rahul@example.test",
    name_from_statement: false,
    pan_conflict: null,
    pan_editable: false,
    profile_completion: 100,
    missing_fields: [],
    removed_with_last_import: false,
    has_statements: true,
  },
  {
    id: "priya",
    name: "Priya Mehta",
    relationship: "spouse",
    relationship_other_label: null,
    origin: "cas",
    pan_masked: "CD•••5678G",
    phone_number: "+91 98201 44556",
    email: "priya@example.test",
    name_from_statement: false,
    pan_conflict: null,
    pan_editable: false,
    profile_completion: 100,
    missing_fields: [],
    removed_with_last_import: false,
    has_statements: true,
  },
  {
    id: "asha",
    name: "Asha Mehta",
    relationship: "parent",
    relationship_other_label: null,
    origin: "cas",
    pan_masked: "EF•••9012H",
    phone_number: null,
    email: "asha@example.test",
    name_from_statement: true,
    pan_conflict: null,
    pan_editable: false,
    profile_completion: 75,
    missing_fields: ["phone_number"],
    removed_with_last_import: false,
    has_statements: true,
  },
];

const fxScopeMembers = fxFamilyMembers.map((m) => ({
  id: m.id,
  name: m.name,
  relationship: m.relationship,
  profile: m,
}));

const fxChangeSummary: ChangeSummary = {
  member_id: "asha",
  member_name: "Asha",
  statement_to: "2026-10-31",
  replaces_to: "2026-09-30",
  new_transactions: 2,
  breakdown: { sip_instalments: 2, purchases: 0, redemptions: 0, switches: 0, other: 0 },
  new_funds: ["Delta Short Duration"],
  new_folios: 1,
  value_change: "18240.00",
  missing_folios: [
    {
      folio_masked: "••••4471",
      fund_name: "Beacon Liquid",
      last_seen_as_of: "2026-09-30",
    },
  ],
};

function installFreshnessFetchStub(freshness: FreshnessResponse = fxFreshnessMfcOutdated): void {
  invalidateApiCache();
  setTokenOverride("fidelity-token");
  window.fetch = async (input: RequestInfo | URL) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    if (url.includes("/freshness")) {
      return new Response(JSON.stringify(structuredClone(freshness)), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }
    if (url.includes("/notifications/preferences")) {
      return new Response(JSON.stringify(structuredClone(fxSettings)), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }
    if (url.includes("/reminders/settings")) {
      return new Response(JSON.stringify(structuredClone(fxReminderMembers)), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }
    if (url.includes("/notifications/unread-count")) {
      return new Response(JSON.stringify({ count: 0 }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }
    return new Response(JSON.stringify({}), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  };
}

export const cases: FidelityCase[] = [
  {
    id: "04/01",
    set: "04",
    state: 1,
    render: () =>
      withApp(
        <div className="p-6">
          <Greeting status="data" summary={fxCurrentSummary} onImport={() => {}} />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "04/02",
    set: "04",
    state: 2,
    render: () =>
      withApp(
        <div className="p-6">
          <FreshnessBar
            rows={fxCasOutdatedRows}
            userId="fidelity-04-02"
            onUpdate={() => {}}
            onOpenFamily={() => {}}
          />
          <Greeting
            status="data"
            summary={fxCurrentSummary}
            freshnessRows={fxCasOutdatedRows}
            mfcLive={false}
            onImport={() => {}}
          />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "04/03",
    set: "04",
    state: 3,
    clicks: ['[data-testid="members-chip"]'],
    render: () =>
      withApp(
        <div className="p-6 pb-72">
          <Greeting
            status="data"
            summary={fxCurrentSummary}
            freshnessRows={fxCasOutdatedRows}
            mfcLive={false}
            onImport={() => {}}
          />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "04/04",
    set: "04",
    state: 4,
    clicks: ['button[aria-label="Portfolio scope"]'],
    render: () => {
      installFreshnessFetchStub(fxFreshnessCasOutdated);
      return withApp(
        <div className="flex justify-end p-6 pb-72">
          <FamilySelector />
        </div>,
        { path: "/home", scope: { members: fxScopeMembers, viewMode: "aggregate", memberId: null } },
      );
    },
  },
  {
    id: "04/05",
    set: "04",
    state: 5,
    render: () => {
      installFreshnessFetchStub(fxFreshnessCasOutdated);
      return withApp(
        <MutualFundsFrame tab="performance">
          <div className="rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-5 text-sm text-[var(--ui-text)]">
            <div className="font-semibold">Portfolio XIRR</div>
            <div className="mt-1 text-2xl font-bold tabular-nums text-[var(--pos-text)]">14.8%</div>
          </div>
        </MutualFundsFrame>,
        { path: "/portfolio/mutual-funds/performance", scope: { userId: "fidelity-04-05" } },
      );
    },
  },
  {
    id: "04/06",
    set: "04",
    state: 6,
    render: () =>
      withApp(
        <ProfileFrame>
          <section className="rounded-[14px] border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-5 shadow-sm">
            <h2 className="font-heading text-lg font-semibold text-[var(--ui-text)]">Family Members</h2>
            <p className="mt-1 text-sm text-[var(--shell-text-body)]">
              The people whose portfolios you track. Add a statement to bring in their funds.
            </p>
            <div className="mt-4 space-y-3">
              {fxFamilyMembers.map((member, index) => (
                <MemberCard
                  key={member.id}
                  member={member}
                  tone={index}
                  accountPhone="+91 98201 11223"
                  accountEmail="rahul@example.test"
                  deleteFundsDisabled={false}
                  freshnessRow={fxCasOutdatedRows.find((r) => r.member_id === member.id)}
                  onUpdateFreshness={() => {}}
                  onEdit={() => {}}
                  onChangeInAccountInfo={() => {}}
                  onDeleteMember={() => {}}
                  onDeleteFunds={() => {}}
                />
              ))}
            </div>
          </section>
        </ProfileFrame>,
        { path: "/profile/family" },
      ),
  },
  {
    id: "04/07",
    set: "04",
    state: 7,
    render: () => {
      installFreshnessFetchStub(fxFreshnessCasOutdated);
      return withApp(
        <ProfileFrame>
          <NotificationsSettingsPanel />
        </ProfileFrame>,
        { path: "/profile/settings/notifications" },
      );
    },
  },
  {
    id: "04/08",
    set: "04",
    state: 8,
    render: () =>
      withApp(
        <div className="p-6">
          <ChangeSummaryDialog summaries={[fxChangeSummary]} onDone={() => {}} />
        </div>,
        { path: "/portfolio/mutual-funds" },
      ),
  },
  {
    id: "FR/01",
    set: "FR",
    state: 1,
    render: () =>
      withApp(
        <div className="p-6">
          <Greeting status="data" summary={fxCurrentSummary} onImport={() => {}} />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "FR/02",
    set: "FR",
    state: 2,
    render: () =>
      withApp(
        <div className="p-6">
          <FreshnessBar
            rows={fxMfcOutdatedRows}
            userId="fidelity-fr-02"
            onUpdate={() => {}}
            onOpenFamily={() => {}}
          />
          <Greeting
            status="data"
            summary={fxCurrentSummary}
            freshnessRows={fxMfcOutdatedRows}
            mfcLive={true}
            onImport={() => {}}
          />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "FR/03",
    set: "FR",
    state: 3,
    clicks: ['[data-testid="members-chip"]'],
    render: () =>
      withApp(
        <div className="p-6 pb-72">
          <Greeting
            status="data"
            summary={fxCurrentSummary}
            freshnessRows={fxMfcOutdatedRows}
            mfcLive={true}
            onImport={() => {}}
          />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "FR/04",
    set: "FR",
    state: 4,
    clicks: ['[data-testid="members-chip"]', '[data-testid="mf-fr-update-priya"]'],
    render: () =>
      withApp(
        <div className="p-6 pb-80">
          <Greeting
            status="data"
            summary={fxCurrentSummary}
            freshnessRows={fxMfcOutdatedRows}
            mfcLive={true}
            onImport={() => {}}
          />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "FR/05",
    set: "FR",
    state: 5,
    render: () => {
      installFreshnessFetchStub(fxFreshnessMfcOutdated);
      return withApp(
        <MutualFundsFrame tab="performance">
          <div className="rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-5 text-sm text-[var(--ui-text)]">
            <div className="font-semibold">Portfolio XIRR</div>
            <div className="mt-1 text-2xl font-bold tabular-nums text-[var(--pos-text)]">14.8%</div>
          </div>
        </MutualFundsFrame>,
        { path: "/portfolio/mutual-funds/performance", scope: { userId: "fidelity-fr-05" } },
      );
    },
  },
  {
    id: "FR/06",
    set: "FR",
    state: 6,
    clicks: ['[data-testid="members-chip"]'],
    render: () =>
      withApp(
        <div className="p-6 pb-72">
          <Greeting
            status="data"
            summary={fxCurrentSummary}
            freshnessRows={[
              {
                ...fxRowRahulCas,
                days: 0,
                last_date: "2026-11-30",
                source: "mfcentral",
                detail: null,
                sources: [{ source: "mfcentral", covered_to: "2026-11-30", detail: null }],
                last_route: "fetch_mfcentral",
                note: "wait_until",
                wait_until: "2026-12-01",
                fetched_at: "2026-11-30T10:42:00+05:30",
              },
              {
                ...fxRowPriyaOutdated,
                status: "up_to_date",
                days: 0,
                last_date: "2026-11-30",
                source: "cas",
                detail: "detailed",
                sources: [{ source: "cas", covered_to: "2026-11-30", detail: "detailed" }],
                last_route: "upload_cas",
              },
              {
                ...fxRowAshaCas,
                status: "due_soon",
                days: 30,
                last_date: "2026-10-31",
                detail: "detailed",
                sources: [{ source: "cas", covered_to: "2026-10-31", detail: "detailed" }],
              },
            ]}
            mfcLive={true}
            onImport={() => {}}
          />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "FR/07",
    set: "FR",
    state: 7,
    clicks: ['[data-testid="members-chip"]'],
    render: () =>
      withApp(
        <div className="p-6 pb-72">
          <Greeting
            status="data"
            summary={fxCurrentSummary}
            freshnessRows={[fxRowRahulNotResponding, fxRowPriyaWaitUntil, fxRowAshaCas]}
            mfcLive={true}
            onImport={() => {}}
          />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "FR/08",
    set: "FR",
    state: 8,
    clicks: ['[data-testid="members-chip"]'],
    render: () =>
      withApp(
        <div className="p-6 pb-80">
          <Greeting
            status="data"
            summary={fxCurrentSummary}
            freshnessRows={[fxRowRahulBothSources, fxRowPriyaOutdated, fxRowAshaCas]}
            mfcLive={true}
            onImport={() => {}}
          />
        </div>,
        { path: "/home" },
      ),
  },
  {
    id: "FR/10",
    set: "FR",
    state: 10,
    render: () => {
      installFreshnessFetchStub(fxFreshnessMfcOutdated);
      return withApp(
        <ProfileFrame>
          <NotificationsSettingsPanel />
        </ProfileFrame>,
        { path: "/profile/settings/notifications" },
      );
    },
  },
];
