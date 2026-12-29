import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
  type RefObject,
} from "react";
import { FreshnessBar } from "../../../components/freshness/FreshnessBar";
import { FreshnessPill } from "../../../components/freshness/FreshnessPill";
import { Button } from "../../../components/ui/button";
import { formatDate } from "../../../lib/format";
import { rowsInScope } from "../../../lib/freshness/format";
import { FR } from "../../../lib/freshness/freshnessCopy";
import { useFreshness } from "../../../lib/freshness/useFreshness";
import { PageLayout } from "../../../shell/layout/PageLayout";
import { useMira } from "../../../shell";
import { AppLink } from "../../../shell/nav/AppLink";
import { paths } from "../../../shell/nav/paths";
import { useAppNavigate } from "../../../shell/nav/useAppNavigate";
import { useRegistry } from "../../../shell/registry/RegistryContext";
import { useImport, useScope } from "../../../shell/scope/ScopeContext";
import type { MfTabId } from "../types";
import { useSearchIntent } from "../../../components/search/useSearchIntent";
import { sectionsForTab } from "../../../lib/pageSections";
import { pageSubtitle as holdingsSubtitle } from "../holdings/holdingsViewCopy";
import { SectionRail } from "./SectionRail";
import { TabDateStrip } from "./TabDateStrip";
import { useRenderedSections } from "./useRenderedSections";
import { useSectionJump } from "./useSectionJump";
import { useSectionSpy } from "./useSectionSpy";

export interface TabDef {
  id: MfTabId;
  label: string;
  title: string;
  subtitle: string;
  to: () => string;
}

// oxlint-disable-next-line react/only-export-components -- tab definitions exported for shell navigation
export const TAB_DEFS: ReadonlyArray<TabDef> = [
  {
    id: "overview",
    label: "Overview",
    title: "All Investments",
    subtitle: "Your family's mutual fund portfolio — holdings, allocation, and performance in one place.",
    to: paths.mutualFunds.root,
  },
  {
    id: "performance",
    label: "Performance",
    title: "Performance",
    subtitle: "Returns, portfolio value over time, and how you stack up against the market.",
    to: paths.mutualFunds.performance,
  },
  {
    id: "allocation",
    label: "Allocation",
    title: "Allocation",
    subtitle: "How your money is spread — by asset class, market cap, category, fund house, and manager.",
    to: paths.mutualFunds.allocation,
  },
  {
    id: "holdings",
    label: "Holdings",
    title: "Holdings",
    subtitle: holdingsSubtitle,
    to: paths.mutualFunds.holdings,
  },
  {
    id: "transactions",
    label: "Transactions",
    title: "Transactions",
    subtitle: "Every rupee in and out of your mutual funds, by period and by fund.",
    to: paths.mutualFunds.transactions,
  },
  {
    id: "overlap",
    label: "Overlap",
    title: "Overlap",
    subtitle: "How much your equity funds duplicate each other's stock picks.",
    to: paths.mutualFunds.overlap,
  },
  {
    id: "tax-and-gains",
    label: "Tax & Gains",
    title: "Tax & Gains",
    subtitle: "Capital gains by tax year, and the estimated tax on them.",
    to: paths.mutualFunds.taxAndGains,
  },
  {
    id: "what-if",
    label: "What-If",
    title: "What-If",
    subtitle: "The tax and costs of a switch, worked out before you make it.",
    to: paths.mutualFunds.whatIf,
  },
  {
    id: "journal",
    label: "Journal",
    title: "Journal",
    subtitle: "Your notes on your mutual funds: decisions, meetings and lessons.",
    to: paths.mutualFunds.journal,
  },
  { id: "vault", label: "Vault", title: "Vault", subtitle: "Your mutual fund documents: official statements, your uploads, and documents we create.", to: paths.mutualFunds.vault },
  {
    id: "analytics",
    label: "Other Analytics",
    title: "Other Analytics",
    subtitle: "Cost, quality, and ranking views that go deeper than the headline dashboard.",
    to: paths.mutualFunds.analytics,
  },
];

interface MfFrameContextValue {
  openMira: () => void;
  scrollRoot: RefObject<HTMLElement | null>;
}

const MfFrameContext = createContext<MfFrameContextValue | null>(null);

// oxlint-disable-next-line react/only-export-components -- frame hook exported for children
export function useMfFrame(): MfFrameContextValue {
  const context = useContext(MfFrameContext);
  if (!context) {
    throw new Error("useMfFrame must be used within MutualFundsFrame");
  }
  return context;
}

export interface MutualFundsFrameProps {
  tab: MfTabId;
  children: ReactNode;
  utility?: ReactNode;
  /** Page-specific header actions (e.g. Journal's export); Overview keeps its built-in Add Investment. */
  actions?: ReactNode;
}

export function MutualFundsFrame({ tab, children, utility, actions: pageActions }: MutualFundsFrameProps) {
  const { openMira: openMiraPanel } = useMira();
  const openMira = useCallback(
    () => openMiraPanel({ page: { card: "mf-overview-glance" } }),
    [openMiraPanel],
  );
  const scrollRoot = useRef<HTMLElement | null>(null);
  const frameRef = useCallback((element: HTMLDivElement | null) => {
    scrollRoot.current = element?.closest("main") ?? null;
  }, []);
  const contextValue = useMemo(() => ({ openMira, scrollRoot }), [openMira]);

  // The section index follows what is actually on the page (a lazy or failed section keeps its anchor), not the static list alone.
  const renderedSections = useRenderedSections(scrollRoot, sectionsForTab(tab));
  const { activeId } = useSectionSpy(scrollRoot, renderedSections);
  // A search result that goes to a section arrives as router state; the frame is shared by all seven tabs, so it carries the jump out.
  useSearchIntent();
  const { jumpTo } = useSectionJump(scrollRoot, renderedSections);

  const { viewMode, memberId, userId } = useScope();
  const { openImport } = useImport();
  const navigate = useAppNavigate();
  const routes = useRegistry();
  const gold = routes.find(route => route.id === "portfolio-gold")?.status === "live";
  const property = routes.find(route => route.id === "portfolio-real-estate")?.status === "live";
  const [addMenuOpen, setAddMenuOpen] = useState(false);
  const addMenuRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!addMenuOpen) return;
    const onPointerDown = (event: MouseEvent) => {
      if (addMenuRef.current && !addMenuRef.current.contains(event.target as Node)) {
        setAddMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onPointerDown);
    return () => document.removeEventListener("mousedown", onPointerDown);
  }, [addMenuOpen]);
  const freshness = useFreshness();
  const scopedFreshness = freshness.data ? rowsInScope(freshness.data.rows, { viewMode, memberId }) : [];
  const navAsOf = freshness.data?.as_of ? formatDate(freshness.data.as_of).replace(/^0(\d)/, "$1") : null;
  const latestStatementIso = scopedFreshness.reduce<string | null>((latest, row) => {
    if (!row.last_date) return latest;
    return !latest || row.last_date > latest ? row.last_date : latest;
  }, null);
  const statementsTo = latestStatementIso ? formatDate(latestStatementIso).replace(/^0(\d)/, "$1") : null;
  const freshnessUserId = userId ?? "";

  const currentTab = TAB_DEFS.find(t => t.id === tab) ?? TAB_DEFS[0];
  const importFor = viewMode === "member" ? memberId ?? undefined : undefined;
  const memberSuffix = importFor ? `?member=${encodeURIComponent(importFor)}` : "";

  const actions =
    tab === "overview" ? (
      <div ref={addMenuRef} className="relative">
        <Button
          type="button"
          data-testid="qf-nav-add-investment"
          data-clickable=""
          data-effect="open"
          aria-expanded={addMenuOpen}
          aria-haspopup="menu"
          onClick={() => setAddMenuOpen(open => !open)}
          onKeyDown={event => {
            if (event.key === "Escape") setAddMenuOpen(false);
          }}
          className="rounded-full px-4 py-2 text-sm font-semibold hover:opacity-95"
        >
          + Add Investment ▾
        </Button>
        {addMenuOpen && (
          <div
            role="menu"
            data-testid="qf-nav-add-investment-menu"
            onKeyDown={event => {
              if (event.key === "Escape") setAddMenuOpen(false);
            }}
            className="absolute right-0 z-40 mt-2 w-60 rounded-xl border border-[var(--ui-border)] bg-[var(--ui-elevated)] p-1 shadow-lg"
          >
            <button
              type="button"
              role="menuitem"
              data-clickable=""
              data-effect="open"
              onClick={() => {
                setAddMenuOpen(false);
                openImport(importFor);
              }}
              className="flex w-full items-center rounded-lg px-3 py-2 text-left text-[13px] font-semibold text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              Mutual fund (CAS upload)
            </button>
            {gold && (
              <button
                type="button"
                role="menuitem"
                data-clickable=""
                data-effect="open"
                onClick={() => {
                  setAddMenuOpen(false);
                  navigate(`${paths.goldAdd()}${memberSuffix}`);
                }}
                className="flex w-full items-center rounded-lg px-3 py-2 text-left text-[13px] font-semibold text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              >
                Gold
              </button>
            )}
            {property && (
              <button
                type="button"
                role="menuitem"
                data-clickable=""
                data-effect="open"
                onClick={() => {
                  setAddMenuOpen(false);
                  navigate(`${paths.realEstateAdd()}${memberSuffix}`);
                }}
                className="flex w-full items-center rounded-lg px-3 py-2 text-left text-[13px] font-semibold text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
              >
                Real estate
              </button>
            )}
          </div>
        )}
      </div>
    ) : pageActions;

  const tabBar = (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-2">
      <nav aria-label="Mutual Funds sections">
        <ul className="flex flex-wrap items-center gap-1">
          {TAB_DEFS.map(def => {
            const isActive = def.id === tab;
            const tabInner = isActive ? (
              <span
                aria-current="page"
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--pos-bg)] px-2.5 py-1.5 text-[12.5px] leading-[1.45] font-semibold text-[var(--pos-text)]"
              >
                {def.label}
              </span>
            ) : (
              <AppLink
                to={def.to()}
                className="inline-flex items-center gap-1.5 rounded-xl px-2.5 py-1.5 text-[12.5px] leading-[1.45] font-medium text-[var(--ui-text-muted)] hover:text-[var(--ui-text)]"
              >
                {def.label}
              </AppLink>
            );
            return def.id === "tax-and-gains" ? (
              <li key={def.id} data-tab={def.id} data-active={isActive} data-mira-card="mf-tax-tab">
                {tabInner}
              </li>
            ) : (
              <li key={def.id} data-tab={def.id} data-active={isActive}>
                {tabInner}
              </li>
            );
          })}
        </ul>
      </nav>
      {utility && <div className="flex items-center">{utility}</div>}
    </div>
  );

  const tabs = (
    <>
      {tabBar}
      <div
        data-testid="mf-fr-asof-bar"
        className="mt-3 flex flex-wrap items-center gap-3 rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] px-4 py-2 text-xs"
      >
        <span className="font-semibold text-[var(--ui-text-muted)]">{FR.dataAsOn}</span>
        {navAsOf && <span>{`NAV ${navAsOf}`}</span>}
        {navAsOf && statementsTo && <span aria-hidden="true">·</span>}
        {statementsTo && <span>{`Statements up to ${statementsTo}`}</span>}
        <FreshnessPill rows={scopedFreshness} />
      </div>
      {freshness.data && (
        <div className="mt-3">
          <FreshnessBar
            key={freshnessUserId}
            rows={scopedFreshness}
            userId={freshnessUserId}
            onUpdate={id => openImport(id)}
            onOpenFamily={() => navigate(paths.profileFamily())}
          />
        </div>
      )}
      <TabDateStrip tab={tab} />
    </>
  );

  return (
    <MfFrameContext.Provider value={contextValue}>
      <div ref={frameRef} className="contents">
        <PageLayout
          title={currentTab.title}
          subtitle={currentTab.subtitle}
          actions={actions}
          tabs={tabs}
        >
          {children}
        </PageLayout>
        <SectionRail sections={renderedSections} activeId={activeId} onJump={jumpTo} />
      </div>
    </MfFrameContext.Provider>
  );
}
