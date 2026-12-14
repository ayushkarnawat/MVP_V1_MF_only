import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { PageSearch } from "../../../components/search/PageSearch";
import { usePageSearchState } from "../../../components/search/usePageSearchState";
import { fetchFundScores } from "@/features/fund-scores/api";
import { fundScoresCopy } from "@/features/fund-scores/fundScoresLogic";
import type { FundScoresPayload, FundScoresUnavailable } from "@/features/fund-scores/types";
import { useScope } from "../../../shell/scope/ScopeContext";
import { SectionCard } from "../common/SectionCard";
import { useMfAnalytics } from "../data/analyticsStore";
import { MutualFundsFrame } from "../frame/MutualFundsFrame";
import { CategoryRankingGroup } from "./CategoryRankingGroup";
import { CostValuationGroup } from "./CostValuationGroup";
import { FundScoresGroup } from "./FundScoresGroup";
import { PerformanceRankingGroup } from "./PerformanceRankingGroup";
import { GROUP_TITLES } from "./otherLogic";
import { filterFundRows } from "./otherSearch";

interface GroupProps {
  id: string;
  anchor?: string;
  index: number;
  title: string;
  description?: string;
  children: React.ReactNode;
}

function Group({ id, anchor, index, title, description, children }: GroupProps) {
  return (
    <section
      id={anchor}
      data-testid={`group-${id}`}
      aria-labelledby={`heading-${id}`}
      className={anchor ? "scroll-mt-6 space-y-3" : "space-y-3"}
    >
      <div className="space-y-1">
        <h2 id={`heading-${id}`} className="flex items-center gap-2 text-base font-semibold text-[var(--ui-text)]">
          <span
            aria-hidden="true"
            className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[var(--ui-divider)] text-xs font-bold text-[var(--ui-text-muted)]"
          >
            {index + 1}
          </span>
          <span>{title}</span>
        </h2>
        {description && <p className="text-sm text-[var(--ui-text-muted)]">{description}</p>}
      </div>
      {children}
    </section>
  );
}

function OtherAnalyticsBody({ query }: { query: string }) {
  const ter = useMfAnalytics("ter");
  const { viewMode, memberId } = useScope();
  const navigate = useNavigate();
  const scope = viewMode === "aggregate" ? "combined" : memberId ?? "";

  const [scoresData, setScoresData] = useState<FundScoresPayload | FundScoresUnavailable | null>(null);
  const [scoresStatus, setScoresStatus] = useState<"loading" | "ready" | "error">("loading");

  const loadScores = useCallback(() => {
    if (!scope) return;
    let active = true;
    setScoresStatus("loading");
    void fetchFundScores(scope)
      .then((res) => {
        if (!active) return;
        setScoresData(res);
        setScoresStatus("ready");
      })
      .catch(() => {
        if (!active) return;
        setScoresStatus("error");
      });
    return () => {
      active = false;
    };
  }, [scope]);

  useEffect(() => loadScores(), [loadScores]);

  const showScorer = !(scoresStatus === "ready" && scoresData?.status === "unavailable");

  if (ter.status === "error") {
    return (
      <div
        role="alert"
        className="rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-card)] p-6 text-center space-y-3"
      >
        <h3 className="text-base font-semibold text-[var(--ui-text)]">
          Couldn't load your analytics
        </h3>
        <p className="text-sm text-[var(--ui-text-muted)]">
          There was a problem reaching our servers. Your data is safe — this is just a connection issue.
        </p>
        <button
          type="button"
          onClick={ter.retry}
          data-clickable=""
          data-effect="retry"
          className="inline-flex items-center justify-center rounded-xl bg-[var(--pos-bg)] px-4 py-2 text-xs font-semibold text-[var(--pos-text)] hover:opacity-90"
        >
          Retry
        </button>
      </div>
    );
  }

  return (
    <div data-testid="analytics-groups" className="flex flex-col gap-6">
      <Group
        id="cost"
        anchor="analytics-cost"
        index={0}
        title={GROUP_TITLES.cost}
        description="How expensive your funds are to hold, and how richly their holdings are priced."
      >
        <CostValuationGroup query={query} />
      </Group>

      {showScorer && (
        <Group
          id="scorer"
          anchor="analytics-scores"
          index={1}
          title={fundScoresCopy.groupTitle}
        >
          <SectionCard
            title={fundScoresCopy.groupTitle}
            state={scoresStatus}
            onRetry={loadScores}
          >
            {scoresData && (
              <FundScoresGroup
                data={scoresData}
                onOpenFund={(schemeId) => navigate(`/explore/funds/${schemeId}`)}
              />
            )}
          </SectionCard>
        </Group>
      )}

      <Group
        id="category"
        anchor="analytics-category"
        index={showScorer ? 2 : 1}
        title={GROUP_TITLES.category}
        description="Your fund returns compared with the average of funds in the same category and plan type, weighted by fund size."
      >
        <CategoryRankingGroup query={query} />
      </Group>

      <Group
        id="ranking"
        anchor="analytics-ranking"
        index={showScorer ? 3 : 2}
        title={GROUP_TITLES.ranking}
        description="Each period compares funds in the same SEBI category and plan type."
      >
        <PerformanceRankingGroup query={query} />
      </Group>
    </div>
  );
}

export default function OtherAnalyticsPage() {
  const { userId } = useScope();
  const { text } = usePageSearchState("analytics");
  const ter = useMfAnalytics("ter");
  const costFunds = ter.data?.funds ?? [];
  const matched = filterFundRows(costFunds, text).length;

  return (
    <MutualFundsFrame
      tab="analytics"
      utility={
        <PageSearch
          pageKey="analytics"
          noun="funds"
          total={costFunds.length}
          matched={matched}
          chipsAllowed={[]}
          userId={userId ?? null}
        />
      }
    >
      <OtherAnalyticsBody query={text} />
    </MutualFundsFrame>
  );
}
