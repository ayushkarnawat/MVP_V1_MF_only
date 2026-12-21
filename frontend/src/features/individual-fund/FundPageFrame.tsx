import { useRef, type ReactNode } from "react";
import * as Popover from "@radix-ui/react-popover";
import { ChevronRight, Ellipsis, Plus } from "lucide-react";
import { ApiError } from "@/lib/apiClient";
import { DISABLED } from "@/lib/clickable";
import { SchemeLogo } from "@/components/SchemeLogo";
import { PageSearch } from "@/components/search/PageSearch";
import { Skeleton } from "@/components/ui/skeleton";
import { AppLink } from "@/shell/nav/AppLink";
import { paths } from "@/shell/nav/paths";
import { useScope } from "@/shell/scope/ScopeContext";
import { fundPageApi } from "./api";
import { useFundPageScope, useFundSection } from "./useFundSection";
import { COMING_SOON, FUND_FRAME_COPY } from "./fundCopy";
import { planPill, shortCategory } from "./fundFormat";
import type { FundPageMode, SummaryResponse } from "./types";

export type FundTab = "overview" | "overlap" | "insights";

export interface FundPageContext {
  schemeId: string;
  scope: string;
  summary: SummaryResponse;
  refreshing: boolean;
}

export interface FundPageFrameProps {
  mode?: FundPageMode;
  basePath?: string;
  schemeId: string;
  tab: FundTab;
  aboveTabs?: (ctx: FundPageContext) => ReactNode;
  /**
   * "none" skips the frame's own header block and its 3-tab nav (breadcrumb, error
   * states, aboveTabs and children stay). For pages that draw their own header and
   * tabs, so the page does not show two of each. Default "full" is unchanged.
   */
  chrome?: "full" | "none";
  children: (ctx: FundPageContext) => ReactNode;
}

export function FundPageFrame({
  schemeId,
  mode = "portfolio",
  basePath,
  tab,
  aboveTabs,
  chrome = "full",
  children,
}: FundPageFrameProps) {
  const fundPath = basePath ?? (mode === "explore"
    ? paths.explore.fund(schemeId)
    : paths.mutualFunds.fund(schemeId));
  const rootPath = mode === "explore" ? paths.explore.root() : paths.mutualFunds.root();
  const scope = useFundPageScope();
  const { userId } = useScope();

  const summary = useFundSection<SummaryResponse>(
    (signal) => fundPageApi.summary(schemeId, scope, signal),
    [schemeId, scope]
  );

  const lastReadyRef = useRef<{
    schemeId: string;
    data: SummaryResponse;
  } | null>(null);

  if (summary.status === "ready" && summary.data) {
    lastReadyRef.current = { schemeId, data: summary.data };
  }

  const data: SummaryResponse | null =
    summary.status === "ready" && summary.data
      ? summary.data
      : summary.status === "loading" &&
          lastReadyRef.current?.schemeId === schemeId
        ? lastReadyRef.current.data
        : null;

  const renderInitialBreadcrumb = () => (
    <nav aria-label="Breadcrumb">
      <ol className="flex items-center gap-2 text-sm text-[var(--ui-text-muted)]">
        <li>
          <AppLink to={mode === "explore" ? rootPath : paths.portfolio()}>
            {mode === "explore" ? FUND_FRAME_COPY.explore : "Investments"}
          </AppLink>
        </li>
        {mode === "portfolio" && (
          <>
            <li aria-hidden="true"><ChevronRight size={14} /></li>
            <li><AppLink to={paths.mutualFunds.root()}>Mutual Funds</AppLink></li>
          </>
        )}
      </ol>
    </nav>
  );

  if (!data) {
    if (
      summary.status === "error" &&
      summary.error instanceof ApiError &&
      summary.error.status === 404
    ) {
      return (
        <section className="space-y-6 font-body text-[var(--shell-text)]">
          {renderInitialBreadcrumb()}
          <div className="space-y-2">
            <h1 className="text-2xl font-bold font-display text-[var(--ui-text)]">
              Fund not found
            </h1>
            <p className="text-sm text-[var(--ui-text-muted)]">
              {mode === "explore" ? FUND_FRAME_COPY.exploreNotFound : "We couldn't find this fund in your portfolio. It may have been removed, or the link may be wrong."}
            </p>
            <div className="pt-2">
              <AppLink
                to={rootPath}
                className="text-sm font-semibold text-[var(--c2)] hover:underline"
              >
                {mode === "explore" ? FUND_FRAME_COPY.backToExplore : "Back to Mutual Funds"}
              </AppLink>
            </div>
          </div>
        </section>
      );
    }

    if (summary.status === "error") {
      return (
        <section className="space-y-6 font-body text-[var(--shell-text)]">
          {renderInitialBreadcrumb()}
          <div className="space-y-2">
            <h1 className="text-2xl font-bold font-display text-[var(--ui-text)]">
              Couldn't load this fund
            </h1>
            <p className="text-sm text-[var(--ui-text-muted)]">
              There was a problem reaching our servers. Your data is safe — this
              is just a connection issue.
            </p>
            <div className="pt-2">
              <button
                type="button"
                onClick={summary.retry}
                className="rounded px-3 py-1.5 text-xs font-semibold bg-[var(--ui-card)] text-[var(--ui-text)] hover:opacity-90 border border-[var(--ui-divider)]"
              >
                Retry
              </button>
            </div>
          </div>
        </section>
      );
    }

    // loading
    return (
      <section className="space-y-6 font-body text-[var(--shell-text)]">
        {renderInitialBreadcrumb()}
        <div role="status" aria-label="Loading fund" className="space-y-4">
          <Skeleton className="h-8 w-64" />
          <Skeleton className="h-4 w-48" />
          <Skeleton className="h-32 w-full" />
        </div>
      </section>
    );
  }

  const ctx: FundPageContext = {
    schemeId,
    scope,
    summary: data,
    refreshing: summary.status !== "ready",
  };

  const scheme = data.scheme;
  const pills = [
    planPill(scheme.plan),
    shortCategory(scheme.category),
    scheme.amc_name,
  ].filter(Boolean);

  return (
    <section
      data-testid="fund-page"
      className="space-y-6 font-body text-[var(--shell-text)]"
    >
      {/* 1. Breadcrumb */}
      <nav aria-label="Breadcrumb">
        <ol className="flex items-center gap-2 text-sm text-[var(--ui-text-muted)]">
          <li>
            <AppLink to={mode === "explore" ? rootPath : paths.portfolio()}>
              {mode === "explore" ? FUND_FRAME_COPY.explore : "Investments"}
            </AppLink>
          </li>
          {mode === "portfolio" && (
            <>
              <li aria-hidden="true"><ChevronRight size={14} /></li>
              <li><AppLink to={paths.mutualFunds.root()}>Mutual Funds</AppLink></li>
            </>
          )}
          <li aria-hidden="true">
            <ChevronRight size={14} />
          </li>
          {tab === "overview" ? (
            <li>
              <span aria-current="page" className="text-[var(--ui-text)] font-medium">
                {scheme.name}
              </span>
            </li>
          ) : (
            <>
              <li>
                <AppLink to={fundPath}>
                  {scheme.name}
                </AppLink>
              </li>
              <li aria-hidden="true">
                <ChevronRight size={14} />
              </li>
              <li>
                <span aria-current="page" className="text-[var(--ui-text)] font-medium">
                  {tab === "overlap" ? "Overlap" : "Insights"}
                </span>
              </li>
            </>
          )}
        </ol>
      </nav>

      {/* 2. Header */}
      {chrome === "full" && (
      <header
        data-testid="fund-header"
        className="flex flex-wrap items-start justify-between gap-4"
      >
        <div className="flex items-start gap-4">
          <SchemeLogo
            amcName={scheme.amc_name}
            schemeName={scheme.name}
            size="lg"
          />
          <div className="space-y-1.5">
            <h1 className="text-2xl font-bold font-display text-[var(--ui-text)]">
              {scheme.name}
            </h1>
            <ul
              aria-label="Fund details"
              className="flex flex-wrap items-center gap-2 text-xs"
            >
              {pills.map((pill) => (
                <li
                  key={pill}
                  data-testid="fund-pill"
                  className="rounded-md border border-[var(--ui-divider)] bg-[var(--ui-card)] px-2 py-0.5 text-[var(--ui-text-muted)]"
                >
                  {pill}
                </li>
              ))}
            </ul>
            {scheme.amc_name && (
              <div>
                <AppLink
                  to={paths.contacts("fund-houses", scheme.amc_name)}
                  className="inline-block text-xs font-medium text-[var(--c2)] hover:underline"
                >
                  {`Contact ${scheme.amc_name}`}
                </AppLink>
              </div>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2">
          <PageSearch
            pageKey="fund"
            noun="funds"
            total={0}
            matched={0}
            chipsAllowed={[]}
            jumpOnly
            userId={userId ?? null}
          />
          {mode === "portfolio" && (
            <>
              <button
                type="button"
                aria-disabled="true"
                title={COMING_SOON}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${DISABLED}`}
              >
                <Plus size={14} aria-hidden="true" />
                <span>Add Investment</span>
              </button>
              <Popover.Root>
                <Popover.Trigger asChild>
                  <button type="button" aria-label="More" data-clickable="" data-effect="open"
                    className="inline-flex items-center justify-center rounded-lg p-1.5">
                    <Ellipsis size={14} aria-hidden="true" />
                  </button>
                </Popover.Trigger>
                <Popover.Portal><Popover.Content align="end" sideOffset={6} className="z-50 rounded-lg border border-[var(--ui-divider)] bg-[var(--ui-card)] p-3 text-sm shadow-lg">
                  <AppLink to={paths.mutualFunds.whatIf({ sell: schemeId })}>What if I sell some?</AppLink>
                </Popover.Content></Popover.Portal>
              </Popover.Root>
            </>
          )}
        </div>
      </header>
      )}

      {/* 3. Above tabs */}
      {aboveTabs?.(ctx)}

      {/* 4. Tab strip */}
      {chrome === "full" && (
      <nav aria-label="Fund sections" className="border-b border-[var(--ui-divider)]">
        <div className="flex gap-6 text-sm font-medium">
          <AppLink
            to={fundPath}
            className="pb-3 text-[var(--ui-text-muted)] hover:text-[var(--ui-text)] transition-colors border-b-2 border-transparent"
            activeClassName="text-[var(--ui-text)] !border-[var(--ui-focus)]"
          >
            Overview
          </AppLink>
          <AppLink
            to={mode === "explore" || basePath ? `${fundPath}/overlap` : paths.mutualFunds.fundOverlap(schemeId)}
            className="pb-3 text-[var(--ui-text-muted)] hover:text-[var(--ui-text)] transition-colors border-b-2 border-transparent"
            activeClassName="text-[var(--ui-text)] !border-[var(--ui-focus)]"
          >
            Overlap
          </AppLink>
          <AppLink
            to={mode === "explore" || basePath ? `${fundPath}/insights` : paths.mutualFunds.fundInsights(schemeId)}
            className="pb-3 text-[var(--ui-text-muted)] hover:text-[var(--ui-text)] transition-colors border-b-2 border-transparent"
            activeClassName="text-[var(--ui-text)] !border-[var(--ui-focus)]"
          >
            Insights
          </AppLink>
        </div>
      </nav>
      )}

      {/* 5. Children */}
      {children(ctx)}
    </section>
  );
}
