import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useNavigate } from "react-router";
import { AdminsPage } from "./features/admins/AdminsPage";
import { AuditPage } from "./features/audit/AuditPage";
import { ContentPage } from "./features/content/ContentPage";
import { EmailPage } from "./features/email/EmailPage";
import { FlagsPage } from "./features/flags/FlagsPage";
import { JobsPage } from "./features/jobs/JobsPage";
import { MfCentralPage } from "./features/mf-central/MfCentralPage";
import { MiraAdminPage } from "./features/mira/MiraAdminPage";
import { PageSpeedPage } from "./features/speed/PageSpeedPage";
import { PrivacyPage } from "./features/privacy/PrivacyPage";
import { PipelinesPage } from "./features/pipelines/PipelinesPage";
import { QualityPage } from "./features/quality/QualityPage";
import { ScorerReviewPage } from "./features/scorer-review/ScorerReviewPage";
import { ReferencePage } from "./features/reference/ReferencePage";
import { ResultsPage } from "./features/results/ResultsPage";
import { SettingsPage } from "./features/settings/SettingsPage";
import { TaxRulesPage } from "./features/settings/TaxRulesPage";
import { SignInPage } from "./features/sign-in/SignInPage";
import { RadarPage } from "./features/radar/RadarPage";
import { SourcesPage } from "./features/sources/SourcesPage";
import { SystemPage } from "./features/system/SystemPage";
import { TodayPage } from "./features/today/TodayPage";
import { fetchMe } from "./features/today/todayApi";
import { UsersPage } from "./features/users/UsersPage";
import { setOnSignedOut } from "./lib/adminApi";
import type { AdminMe } from "./lib/adminTypes";
import { can } from "./lib/permissions";
import { AdminShell } from "./shell/AdminShell";

type AuthState =
  | { status: "loading" }
  | { status: "unauthenticated" }
  | { status: "ready"; me: AdminMe };

function NotAllowedPage() {
  return (
    <div role="alert">
      <p>You are not allowed to open this page.</p>
    </div>
  );
}

function SignInRoute() {
  const navigate = useNavigate();
  return <SignInPage onSignedIn={() => navigate("/admin", { replace: true })} />;
}

function ProtectedAdminLayout() {
  const [auth, setAuth] = useState<AuthState>({ status: "loading" });

  useEffect(() => {
    let cancelled = false;
    setOnSignedOut(() => {
      if (!cancelled) setAuth({ status: "unauthenticated" });
    });
    fetchMe()
      .then((me) => {
        if (!cancelled) setAuth({ status: "ready", me });
      })
      .catch(() => {
        if (!cancelled) setAuth({ status: "unauthenticated" });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (auth.status === "loading") {
    // Not null: a slow or hung /me call used to look exactly like a blank site.
    return <p role="status" data-testid="mf-ad-loading">Loading…</p>;
  }

  if (auth.status === "unauthenticated") {
    return <Navigate to="/admin/sign-in" replace />;
  }

  const { me } = auth;

  return (
    <AdminShell initialMe={me}>
      <Routes>
        <Route index element={<TodayPage />} />
        <Route path="jobs" element={<JobsPage me={me} />} />
        <Route path="audit" element={<AuditPage />} />
        <Route
          path="admins"
          element={can(me, "admins.manage") ? <AdminsPage me={me} /> : <NotAllowedPage />}
        />
        <Route path="results" element={<ResultsPage me={me} />} />
        <Route path="pipelines" element={<PipelinesPage me={me} />} />
        <Route path="imports" element={<QualityPage me={me} />} />
        <Route path="sources" element={<SourcesPage me={me} />} />
        <Route path="radar" element={<RadarPage me={me} />} />
        <Route path="mira" element={<MiraAdminPage me={me} />} />
        <Route path="settings" element={<SettingsPage me={me} />} />
        <Route path="tax-rules" element={<TaxRulesPage me={me} />} />
        {/* Tax D3: the page moved to its own menu entry; the old address still opens it. */}
        <Route path="settings/tax-rules" element={<Navigate to="/admin/tax-rules" replace />} />
        <Route path="reference" element={<ReferencePage me={me} />} />
        <Route path="reference/:tab" element={<ReferencePage me={me} />} />
        <Route path="flags" element={<FlagsPage me={me} />} />
        <Route path="users" element={<UsersPage me={me} />} />
        <Route path="users/:id" element={<UsersPage me={me} />} />
        <Route path="privacy" element={<PrivacyPage me={me} />} />
        <Route path="email" element={<EmailPage me={me} />} />
        <Route path="mf-central" element={<MfCentralPage me={me} />} />
        <Route path="speed" element={<PageSpeedPage />} />
        <Route path="system" element={<SystemPage />} />
        <Route path="content" element={<ContentPage me={me} />} />
        <Route path="scorer-review" element={can(me, "scorer.review") ? <ScorerReviewPage me={me} /> : <NotAllowedPage />} />
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Routes>
    </AdminShell>
  );
}

export function AdminApp() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/admin/sign-in" element={<SignInRoute />} />
        <Route path="/admin/*" element={<ProtectedAdminLayout />} />
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
