import { Suspense, useEffect, useRef } from "react";
import { Outlet, useLocation } from "react-router";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";
import { PageBoundary } from "./PageBoundary";
import { PageState } from "./PageState";
import { usePageTitle } from "./usePageTitle";
import { useRegistry } from "../registry/RegistryContext";
import { FreshnessBar } from "../../components/freshness/FreshnessBar";
import { BackgroundReports } from "../../components/reports/BackgroundReports";
import { useAuth } from "../../features/auth/AuthContext";
import { rowsInScope } from "../../lib/freshness/format";
import { useFreshness } from "../../lib/freshness/useFreshness";
import { rememberBack } from "../nav/modeMemory";
import { paths } from "../nav/paths";
import { resolveRoute } from "../nav/resolve";
import { useAppNavigate } from "../nav/useAppNavigate";
import { MemberBanners } from "../scope/MemberBanners";
import { useImport, useScope } from "../scope/ScopeContext";

export function AppLayout() {
  const { pathname } = useLocation();
  const pageArea = useRef<HTMLElement>(null);
  const routes = useRegistry();
  const scope = useScope();
  const { openImport } = useImport();
  let authUserId: string | null = null;
  try {
    // oxlint-disable-next-line react-hooks/rules-of-hooks -- useAuth is always called; it only throws without a provider
    authUserId = useAuth().me?.user_id ?? null;
  } catch {
    authUserId = null;
  }
  const navigate = useAppNavigate();
  const freshness = useFreshness();
  const isHome = resolveRoute(pathname, routes)?.id === "home";
  const scopedFreshness = freshness.data
    ? rowsInScope(freshness.data.rows, { viewMode: scope.viewMode, memberId: scope.memberId })
    : [];
  const freshnessUserId = authUserId ?? scope.userId ?? "";
  usePageTitle(pathname);
  // Back (in Portfolio mode) returns to the last non-Portfolio page; rememberBack ignores everything else.
  useEffect(() => { rememberBack(pathname, routes); }, [pathname, routes]);
  useEffect(() => { pageArea.current?.scrollTo?.({ top: 0, left: 0 }); }, [pathname]);
  return <div className="flex h-screen overflow-hidden bg-[var(--shell-page)] text-[var(--shell-text)]">
    <BackgroundReports />
    <Sidebar pathname={pathname} />
    <div className="flex min-w-0 flex-1 flex-col">
      <TopBar />
      <main ref={pageArea} data-mira-page="" className="min-h-0 flex-1 overflow-y-auto p-6">
        {isHome && freshness.data && (
          <FreshnessBar
            key={freshnessUserId}
            rows={scopedFreshness}
            userId={freshnessUserId}
            onUpdate={id => openImport(id)}
            onOpenFamily={() => navigate(paths.profileFamily())}
          />
        )}
        {scope.viewMode === "member" && scope.selectedMember?.profile && <MemberBanners />}
        <PageBoundary key={pathname}><Suspense fallback={<PageState state="loading" />}><Outlet /></Suspense></PageBoundary>
      </main>
    </div>
  </div>;
}
