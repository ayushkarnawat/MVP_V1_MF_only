import { useRef } from "react";
import type { ReactNode } from "react";
import { AuditPage } from "@/admin/features/audit/AuditPage";
import {
  AUDIT_DEFAULT_FILTER,
  AUDIT_NOW,
  auditChainValid,
  auditMockup,
  idleWarning,
} from "@/admin/features/audit/fixtures";
import { ContentPage } from "@/admin/features/content/ContentPage";
import { contentConsents, contentOwner } from "@/admin/features/content/fixtures";
import { EmailPage } from "@/admin/features/email/EmailPage";
import { emailMockup, emailOwner } from "@/admin/features/email/fixtures";
import { FlagsPage } from "@/admin/features/flags/FlagsPage";
import { flagsMockup, flagsOwner } from "@/admin/features/flags/fixtures";
import { JobsPage } from "@/admin/features/jobs/JobsPage";
import { JOBS_NOW, jobsMockup, jobsOwner } from "@/admin/features/jobs/fixtures";
import { PrivacyPage } from "@/admin/features/privacy/PrivacyPage";
import { privacyMockup, privacyOwner } from "@/admin/features/privacy/fixtures";
import { QualityPage } from "@/admin/features/quality/QualityPage";
import { qualityMockup, qualityOps } from "@/admin/features/quality/fixtures";
import { ReferencePage } from "@/admin/features/reference/ReferencePage";
import { escalationQueue, referenceOps } from "@/admin/features/reference/fixtures";
import { SettingsPage } from "@/admin/features/settings/SettingsPage";
import { TaxRulesPage } from "@/admin/features/settings/TaxRulesPage";
import {
  settingsHistory,
  settingsMockup,
  settingsOwner,
} from "@/admin/features/settings/fixtures";
import { SignInPage } from "@/admin/features/sign-in/SignInPage";
import { stateCodeStep } from "@/admin/features/sign-in/fixtures";
import { RadarPage } from "@/admin/features/radar/RadarPage";
import { radarAhead, radarAll, radarDecision, radarItem, radarOwner, radarQuiet } from "@/admin/features/radar/fixtures";
import { SourcesPage } from "@/admin/features/sources/SourcesPage";
import { sourcesOneMoved, sourcesOps } from "@/admin/features/sources/fixtures";
import { SystemPage } from "@/admin/features/system/SystemPage";
import { systemMockup } from "@/admin/features/system/fixtures";
import { TodayPage } from "@/admin/features/today/TodayPage";
import { TODAY_NOW, meOwner, todayAttention } from "@/admin/features/today/fixtures";
import { UsersPage } from "@/admin/features/users/UsersPage";
import { accountMockup, usersOwner } from "@/admin/features/users/fixtures";
import type { AdminMe } from "@/admin/lib/adminTypes";
import { AdminShell } from "@/admin/shell/AdminShell";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

function AdminFetchStub({
  me = meOwner,
  onFetch,
  children,
}: {
  me?: AdminMe;
  onFetch?: (url: string) => unknown;
  children: ReactNode;
}) {
  const installed = useRef(false);
  if (!installed.current) {
    installed.current = true;
    window.fetch = async (input: RequestInfo | URL) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      const body = url.includes("/admin/me") ? me : (onFetch?.(url) ?? {});
      return new Response(JSON.stringify(body), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    };
  }
  return <>{children}</>;
}

export const cases: FidelityCase[] = [
  {
    id: "AD/01",
    set: "AD",
    state: 1,
    render: () =>
      withApp(
        <AdminFetchStub>
          <SignInPage initialState={stateCodeStep} />
        </AdminFetchStub>,
        { path: "/admin/sign-in" },
      ),
  },
  {
    id: "AD/02",
    set: "AD",
    state: 2,
    render: () =>
      withApp(
        <AdminFetchStub me={meOwner}>
          <AdminShell initialMe={meOwner}>
            <TodayPage initialData={todayAttention} nowIso={TODAY_NOW} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin" },
      ),
  },
  {
    id: "AD/03",
    set: "AD",
    state: 3,
    clicks: ['[data-job="nav-daily"] [data-testid="mf-ad-jobs-run-now"]'],
    render: () =>
      withApp(
        <AdminFetchStub me={jobsOwner}>
          <AdminShell initialMe={jobsOwner}>
            <JobsPage initialData={jobsMockup} me={jobsOwner} nowIso={JOBS_NOW} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/jobs" },
      ),
  },
  {
    id: "AD/04",
    set: "AD",
    state: 4,
    render: () =>
      withApp(
        <AdminFetchStub me={qualityOps}>
          <AdminShell initialMe={qualityOps}>
            <QualityPage initialData={qualityMockup} me={qualityOps} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/imports" },
      ),
  },
  {
    id: "AD/07",
    set: "AD",
    state: 7,
    render: () =>
      withApp(
        <AdminFetchStub me={sourcesOps}>
          <AdminShell initialMe={sourcesOps}>
            <SourcesPage initialData={sourcesOneMoved} me={sourcesOps} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/sources" },
      ),
  },
  {
    id: "AD/08",
    set: "AD",
    state: 8,
    clicks: ['[data-testid="mf-ad-settings-row"]:nth-child(4) [data-effect="open-history"]'],
    render: () =>
      withApp(
        <AdminFetchStub
          me={settingsOwner}
          onFetch={(url) => (url.includes("/history") ? settingsHistory : {})}
        >
          <AdminShell initialMe={settingsOwner}>
            <SettingsPage initialData={settingsMockup} me={settingsOwner} now="2026-12-01" />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/settings" },
      ),
  },
  {
    id: "AD/10",
    set: "AD",
    state: 10,
    render: () =>
      withApp(
        <AdminFetchStub me={referenceOps}>
          <AdminShell initialMe={referenceOps}>
            <ReferencePage initialData={escalationQueue} me={referenceOps} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/reference/escalation" },
      ),
  },
  {
    id: "AD/11",
    set: "AD",
    state: 11,
    render: () =>
      withApp(
        <AdminFetchStub me={flagsOwner}>
          <AdminShell initialMe={flagsOwner}>
            <FlagsPage initialData={flagsMockup} me={flagsOwner} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/flags" },
      ),
  },
  {
    id: "AD/12",
    set: "AD",
    state: 12,
    render: () =>
      withApp(
        <AdminFetchStub me={usersOwner}>
          <AdminShell initialMe={usersOwner}>
            <UsersPage initialData={accountMockup} me={usersOwner} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/users/7f3c" },
      ),
  },
  {
    id: "AD/13",
    set: "AD",
    state: 13,
    clicks: ['[data-testid="mf-ad-users-breakglass-open"]'],
    render: () =>
      withApp(
        <AdminFetchStub me={usersOwner}>
          <AdminShell initialMe={usersOwner}>
            <UsersPage initialData={accountMockup} me={usersOwner} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/users/7f3c" },
      ),
  },
  {
    id: "AD/14",
    set: "AD",
    state: 14,
    render: () =>
      withApp(
        <AdminFetchStub me={idleWarning}>
          <AdminShell initialMe={idleWarning}>
            <AuditPage
              initialData={auditMockup}
              initialFilter={AUDIT_DEFAULT_FILTER}
              initialChain={auditChainValid}
              nowIso={AUDIT_NOW}
            />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/audit" },
      ),
  },
  {
    id: "AD/15",
    set: "AD",
    state: 15,
    render: () =>
      withApp(
        <AdminFetchStub me={contentOwner}>
          <AdminShell initialMe={contentOwner}>
            <ContentPage initialData={contentConsents} me={contentOwner} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/content" },
      ),
  },
  {
    id: "AD/16",
    set: "AD",
    state: 16,
    render: () =>
      withApp(
        <AdminFetchStub me={privacyOwner}>
          <AdminShell initialMe={privacyOwner}>
            <PrivacyPage initialData={privacyMockup} me={privacyOwner} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/privacy" },
      ),
  },
  {
    id: "AD/17",
    set: "AD",
    state: 17,
    render: () =>
      withApp(
        <AdminFetchStub me={emailOwner}>
          <AdminShell initialMe={emailOwner}>
            <EmailPage initialData={emailMockup} me={emailOwner} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/email" },
      ),
  },
  {
    id: "AD/18",
    set: "AD",
    state: 18,
    render: () =>
      withApp(
        <AdminFetchStub me={meOwner}>
          <AdminShell initialMe={meOwner}>
            <SystemPage initialData={systemMockup} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/system" },
      ),
  },
  {
    id: "RR/01",
    set: "RR",
    state: 1,
    render: () =>
      withApp(
        <AdminFetchStub me={radarOwner}>
          <AdminShell initialMe={radarOwner}>
            <RadarPage me={radarOwner} initialData={radarDecision} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/radar" },
      ),
  },
  {
    id: "RR/02",
    set: "RR",
    state: 2,
    render: () =>
      withApp(
        <AdminFetchStub me={radarOwner}>
          <AdminShell initialMe={radarOwner}>
            <RadarPage me={radarOwner} initialData={radarQuiet} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/radar" },
      ),
  },
  {
    id: "RR/03",
    set: "RR",
    state: 3,
    clicks: ['.ufa-seg button:nth-child(3)'],
    render: () =>
      withApp(
        <AdminFetchStub me={radarOwner} onFetch={() => radarAhead}>
          <AdminShell initialMe={radarOwner}>
            <RadarPage me={radarOwner} initialData={radarDecision} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/radar" },
      ),
  },
  {
    id: "RR/04",
    set: "RR",
    state: 4,
    clicks: ['.ufa-seg button:nth-child(4)'],
    render: () =>
      withApp(
        <AdminFetchStub me={radarOwner} onFetch={() => radarAll}>
          <AdminShell initialMe={radarOwner}>
            <RadarPage me={radarOwner} initialData={radarDecision} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/radar" },
      ),
  },
  {
    id: "RR/05",
    set: "RR",
    state: 5,
    clicks: ['.ufa-radar-title'],
    render: () =>
      withApp(
        <AdminFetchStub me={radarOwner} onFetch={() => radarItem}>
          <AdminShell initialMe={radarOwner}>
            <RadarPage me={radarOwner} initialData={radarDecision} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/radar" },
      ),
  },
  {
    id: "RR/06",
    set: "RR",
    state: 6,
    clicks: ['.ufa-radar-title', '[data-effect="copy-radar-item"]'],
    render: () => {
      // The capture browser refuses the clipboard; the approved picture shows a copy that worked.
      Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: async () => {} } });
      return withApp(
        <AdminFetchStub me={radarOwner} onFetch={() => radarItem}>
          <AdminShell initialMe={radarOwner}>
            <RadarPage me={radarOwner} initialData={radarDecision} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/radar" },
      );
    },
  },
  {
    id: "RR/07",
    set: "RR",
    state: 7,
    clicks: ['.ufa-radar-title', '[data-effect="decide-radar-action"]'],
    render: () =>
      withApp(
        <AdminFetchStub me={radarOwner} onFetch={() => radarItem}>
          <AdminShell initialMe={radarOwner}>
            <RadarPage me={radarOwner} initialData={radarDecision} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/radar" },
      ),
  },
];
