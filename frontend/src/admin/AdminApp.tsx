import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useNavigate } from "react-router";
import { AdminsPage } from "./features/admins/AdminsPage";
import { AuditPage } from "./features/audit/AuditPage";
import { JobsPage } from "./features/jobs/JobsPage";
import { SignInPage } from "./features/sign-in/SignInPage";
import { TodayPage } from "./features/today/TodayPage";
import { fetchMe } from "./features/today/todayApi";
import { setOnSignedOut } from "./lib/adminApi";
import type { AdminMe } from "./lib/adminTypes";
import { can } from "./lib/permissions";
import { AdminShell } from "./shell/AdminShell";

const UNBUILT_MODULES = [
  "results",
  "pipelines",
  "imports",
  "sources",
  "settings",
  "reference",
  "flags",
  "users",
  "privacy",
  "email",
  "mf-central",
  "system",
  "content",
] as const;

type AuthState =
  | { status: "loading" }
  | { status: "unauthenticated" }
  | { status: "ready"; me: AdminMe };

function UnbuiltModulePage({ name }: { name: string }) {
  return (
    <div>
      <h1>{name}</h1>
      <p>This module is not built in this branch.</p>
    </div>
  );
}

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
    return null;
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
        {UNBUILT_MODULES.map((mod) => (
          <Route key={mod} path={mod} element={<UnbuiltModulePage name={mod} />} />
        ))}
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
