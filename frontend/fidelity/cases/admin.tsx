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
import { JobsPage } from "@/admin/features/jobs/JobsPage";
import { JOBS_NOW, jobsMockup, jobsOwner } from "@/admin/features/jobs/fixtures";
import { IntakePage } from "@/admin/features/pipelines/IntakePage";
import { PipelinesPage } from "@/admin/features/pipelines/PipelinesPage";
import {
  PIPELINES_NOW,
  dueListMockup,
  intakeDryRun,
  pipelinesOps,
} from "@/admin/features/pipelines/fixtures";
import { QualityPage } from "@/admin/features/quality/QualityPage";
import { qualityMockup, qualityOps } from "@/admin/features/quality/fixtures";
import { SignInPage } from "@/admin/features/sign-in/SignInPage";
import { stateCodeStep } from "@/admin/features/sign-in/fixtures";
import { SourcesPage } from "@/admin/features/sources/SourcesPage";
import { sourcesOneMoved, sourcesOps } from "@/admin/features/sources/fixtures";
import { TodayPage } from "@/admin/features/today/TodayPage";
import { TODAY_NOW, meOwner, todayAttention } from "@/admin/features/today/fixtures";
import type { AdminMe } from "@/admin/lib/adminTypes";
import { AdminShell } from "@/admin/shell/AdminShell";
import type { FidelityCase } from "../types";
import { withApp } from "../withApp";

function AdminFetchStub({ me = meOwner, children }: { me?: AdminMe; children: ReactNode }) {
  const installed = useRef(false);
  if (!installed.current) {
    installed.current = true;
    window.fetch = async (input: RequestInfo | URL) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      const body = url.includes("/admin/me") ? me : {};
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
    id: "AD/05",
    set: "AD",
    state: 5,
    render: () =>
      withApp(
        <AdminFetchStub me={pipelinesOps}>
          <AdminShell initialMe={pipelinesOps}>
            <PipelinesPage initialData={dueListMockup} me={pipelinesOps} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/pipelines" },
      ),
  },
  {
    id: "AD/06",
    set: "AD",
    state: 6,
    render: () =>
      withApp(
        <AdminFetchStub me={pipelinesOps}>
          <AdminShell initialMe={pipelinesOps}>
            <IntakePage initialData={intakeDryRun} me={pipelinesOps} nowIso={PIPELINES_NOW} />
          </AdminShell>
        </AdminFetchStub>,
        { path: "/admin/pipelines/intake" },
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
];
