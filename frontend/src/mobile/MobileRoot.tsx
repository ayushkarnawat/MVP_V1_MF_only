import { Suspense, useEffect, useState } from "react";
import { LivesView, MiraErrorBoundary, useMira, useScope } from "@/shell";
import { paths } from "@/shell/nav/paths";
import { useAuth } from "../features/auth/AuthContext";
import { MobileAppShell } from "./shell/MobileAppShell";
import type { MobileTab } from "./shell/MobileBottomNav";
import { MobileDashboardView } from "./features/dashboard/MobileDashboardView";
import { MobileAnalyticsView } from "./features/analytics/MobileAnalyticsView";
import { ScenariosScreen } from "../features/scenarios/ScenariosScreen";
import { MobileImportView } from "./features/import/MobileImportView";
import { ThemeToggle } from "../components/ThemeToggle";
import { LogOut } from "lucide-react";
import { LogoutConfirmDialog } from "../features/profile/LogoutConfirmDialog";

export function MobileRoot() {
  const { loading, logout } = useAuth();
  const [confirmLogout, setConfirmLogout] = useState(false);
  const [importNotice, setImportNotice] = useState<{ text: string; details?: string[] } | null>(null);
  const [activeTab, setActiveTab] = useState<MobileTab>("dashboard");
  const [isDetailOpen, setIsDetailOpen] = useState(false);
  const [importTargetMemberId, setImportTargetMemberId] = useState<string | undefined>(undefined);

  const { showHome, onPhoneOpen, activeSheet, closeSheet, status: miraStatus } = useMira();
  const { viewMode, memberId, selectedMember, scopeKey } = useScope();
  const showLives = activeSheet === "lives";
  useEffect(() => { if (showLives) { setIsDetailOpen(false); setActiveTab("dashboard"); } }, [showLives]);
  const homeShown = !loading && activeTab === "dashboard" && !isDetailOpen;
  useEffect(() => showHome?.(homeShown), [homeShown, showHome]);

  // Mira's "Open" buttons carry the website's addresses. These four have a screen here.
  useEffect(() => {
    onPhoneOpen?.(href => {
      const path = href.split(/[?#]/)[0];
      const tab: MobileTab | undefined = path === paths.home() ? "dashboard"
        : path === paths.mutualFunds.analytics() ? "analytics"
          : path === paths.scenarios() ? "scenarios"
            : path === paths.import() ? "import" : undefined;
      if (!tab) return false;
      setIsDetailOpen(false);
      setActiveTab(tab);
      return true;
    });
    return () => onPhoneOpen?.(null);
  }, [onPhoneOpen]);

  const headerAction = (
    <div className="flex items-center gap-1">
      <ThemeToggle className="h-9 w-9 rounded-xl" />
      <button
        onClick={() => setConfirmLogout(true)}
        className="h-9 w-9 rounded-xl flex items-center justify-center text-[var(--color-text-secondary)] hover:text-[var(--color-negative)] hover:bg-[var(--color-bg)] active:scale-90 transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-negative)]"
        aria-label="Logout"
        title="Logout"
        type="button"
      >
        <LogOut className="h-4 w-4" />
      </button>
      <LogoutConfirmDialog isOpen={confirmLogout} onCancel={() => setConfirmLogout(false)} onConfirm={logout} />
    </div>
  );

  const handleTabChange = (tab: MobileTab) => {
    if (tab === "import") setImportNotice(null);
    setIsDetailOpen(false);
    setActiveTab(tab);
  };

  const handleNavigateImport = (memberId?: string) => {
    setImportTargetMemberId(memberId);
    handleTabChange("import");
  };

  if (loading) {
    return (
      <MobileAppShell isLoading rightAction={headerAction}>
        <div />
      </MobileAppShell>
    );
  }

  return (
    <MobileAppShell
      activeTab={activeTab}
      onTabChange={handleTabChange}
      rightAction={headerAction}
      hideHeader={isDetailOpen}
    >
      {activeTab === "dashboard" && showLives && (
        <MiraErrorBoundary fallback={() => null} onError={() => closeSheet?.()}>
          <Suspense fallback={null}>
            <LivesView
              phone
              key={scopeKey}
              memberName={selectedMember?.name ?? miraStatus?.name ?? ""}
              memberId={viewMode === "member" ? memberId : null}
              language={miraStatus?.language}
              onClose={() => closeSheet?.()}
            />
          </Suspense>
        </MiraErrorBoundary>
      )}
      {activeTab === "dashboard" && !showLives && (
        <MobileDashboardView
          importNotice={importNotice} onDismissImportNotice={() => setImportNotice(null)}
          onNavigateImport={handleNavigateImport}
          onDetailViewToggle={setIsDetailOpen}
        />
      )}

      {activeTab === "analytics" && <MobileAnalyticsView />}
      {activeTab === "scenarios" && <ScenariosScreen />}

      {activeTab === "import" && (
        <MobileImportView
          onNavigateDashboard={(notice) => { setImportNotice(notice ?? null); handleTabChange("dashboard"); }}
          defaultMemberId={importTargetMemberId}
        />
      )}
    </MobileAppShell>
  );
}


