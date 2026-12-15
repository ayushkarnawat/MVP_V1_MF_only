import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router";
import { AdminErrorBoundary } from "./AdminErrorBoundary";
import { fetchMe, signOut } from "../features/today/todayApi";
import { setOnSignedOut } from "../lib/adminApi";
import type { AdminMe } from "../lib/adminTypes";
import { AdminSidebar } from "./AdminSidebar";
import { AdminTopBar } from "./AdminTopBar";
import { SessionBanner } from "./SessionBanner";
import "./adminShell.css";

interface AdminShellProps {
  initialMe?: AdminMe;
  children?: ReactNode;
}

export function AdminShell({ initialMe, children }: AdminShellProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const [me, setMe] = useState<AdminMe | undefined>(initialMe);
  const [secondsLeft, setSecondsLeft] = useState<number>(
    initialMe?.idle_seconds_left ?? 1800,
  );

  useEffect(() => {
    setOnSignedOut(() => navigate("/admin/sign-in"));
  }, [navigate]);

  useEffect(() => {
    if (initialMe !== undefined) return;
    void fetchMe()
      .then((next) => {
        setMe(next);
        setSecondsLeft(next.idle_seconds_left);
      })
      .catch(() => {});
  }, [initialMe]);

  useEffect(() => {
    const tick = window.setInterval(() => {
      setSecondsLeft((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => window.clearInterval(tick);
  }, []);

  useEffect(() => {
    const poll = window.setInterval(() => {
      void fetchMe()
        .then((next) => {
          setMe(next);
          setSecondsLeft(next.idle_seconds_left);
        })
        .catch(() => {});
    }, 60_000);
    return () => window.clearInterval(poll);
  }, []);

  async function handleSignOut() {
    try {
      await signOut();
    } catch {
      // navigate even if already signed out
    }
    navigate("/admin/sign-in");
  }

  if (!me) {
    return null;
  }

  const liveMe: AdminMe = { ...me, idle_seconds_left: secondsLeft };

  return (
    <div className="ufa-shell" data-testid="mf-ad-shell">
      <AdminSidebar me={liveMe} onSignOut={handleSignOut} />
      <div className="ufa-main">
        <AdminTopBar me={liveMe} secondsLeft={secondsLeft} />
        <SessionBanner
          me={liveMe}
          disablePolling
          onMeChange={(next) => {
            setMe(next);
            setSecondsLeft(next.idle_seconds_left);
          }}
        />
        <main className="ufa-content">
          <AdminErrorBoundary key={location.pathname}>{children ?? <Outlet />}</AdminErrorBoundary>
        </main>
      </div>
    </div>
  );
}
