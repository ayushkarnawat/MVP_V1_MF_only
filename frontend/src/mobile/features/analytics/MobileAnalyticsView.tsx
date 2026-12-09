import { ValuationSection } from "@/features/analytics/ValuationSection";
import { OverlapSection } from "@/features/analytics/OverlapSection";
import { AssetAllocationSection } from "@/features/analytics/AssetAllocationSection";
import { useEffect, useState } from "react";
import { useInRouterContext, useNavigate } from "react-router";
import { formatIndianCurrency } from "@/lib/decimal";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { AlertCircle, RefreshCw } from "lucide-react";
import { isSectionSettled, useAnalyticsScope } from "@/features/analytics/useAnalyticsScope";
import { AllocationSection } from "@/features/analytics/AllocationSection";
import { StockHoldingsSection } from "@/features/analytics/StockHoldingsSection";
import { CapAllocationSection } from "@/features/analytics/CapAllocationSection";
import { TerSection } from "@/features/analytics/TerSection";
import { CategoryRankingSection } from "@/features/analytics/CategoryRankingSection";
import { FundManagerSection } from "@/features/analytics/FundManagerSection";
import { InvestmentWithdrawalSection } from "@/features/analytics/InvestmentWithdrawalSection";
import { BenchmarkSection } from "@/features/analytics/BenchmarkSection";
import { FundScoreDetailModal } from "@/features/analytics/FundScoreDetailModal";
import { fetchFundScores } from "@/features/fund-scores/api";
import type { FundScoresPayload, FundScoresUnavailable } from "@/features/fund-scores/types";
import { MobileFundScores } from "./MobileFundScores";
import type {
  ValuationSummary,
  OverlapSummary,
  AssetAllocationSummary,
  CapAllocationSummary,
  StockHoldingsSummary,
  AnalyticsAllocationSummary,
  AnalyticsSectionName,
  CategoryRankingSummary,
  FundManagerAllocationSummary,
  DirectRegularTerComparison,
  FundVsBenchmarkSummary,
  InvestmentWithdrawalResult,
  PortfolioBenchmarkSummary,
  PortfolioScoreSummary,
  WeightedTerSummary,
} from "@/features/analytics/types";

export interface MobileAnalyticsViewProps {
  memberId?: string | null;
}

const AGGREGATE_FIELD: Record<AnalyticsSectionName, string> = {
  allocation: "allocation",
  stock_holdings: "stock_holdings",
  valuation: "valuation",
  overlap: "overlap",
  asset_allocation: "asset_allocation",
  cap_allocation: "cap_allocation",
  ter: "ter",
  ter_direct_regular: "ter",
  benchmark: "benchmark",
  benchmark_funds: "comparison",
  category_ranking: "ranking",
  ranking: "ranking",
  score: "score",
  investment_withdrawal: "data",
  fund_manager: "fund_manager",
};

function MobileFundScoresRouted({ data }: { data: FundScoresPayload | FundScoresUnavailable }) {
  const navigate = useNavigate();
  return <MobileFundScores data={data} onOpenFund={(schemeId) => navigate(`/explore/funds/${schemeId}`)} />;
}

export function MobileAnalyticsView({ memberId = null }: MobileAnalyticsViewProps) {
  const inRouter = useInRouterContext();
  const isAggregate = !memberId;
  const scope = memberId || "combined";
  const { sections, fetchError, hasFailedSection, isRetrying, retry } = useAnalyticsScope(scope);

  function unwrap<T>(name: AnalyticsSectionName): T | null {
    const payload = sections[name]?.payload;
    if (!payload) return null;
    return (isAggregate ? (payload as Record<string, unknown>)[AGGREGATE_FIELD[name]] : payload) as T;
  }

  const allocation = unwrap<AnalyticsAllocationSummary>("allocation");
  const stockHoldings = unwrap<StockHoldingsSummary>("stock_holdings");
  const valuation = unwrap<ValuationSummary>("valuation");
  const overlap = unwrap<OverlapSummary>("overlap");
  const assetAllocation = unwrap<AssetAllocationSummary>("asset_allocation");
  const capAllocation = unwrap<CapAllocationSummary>("cap_allocation");
  const ter = unwrap<WeightedTerSummary>("ter");
  const terComparison = unwrap<DirectRegularTerComparison>("ter_direct_regular");
  const ranking = unwrap<CategoryRankingSummary>("category_ranking");
  const fundManager = unwrap<FundManagerAllocationSummary>("fund_manager");
  const scoreSummary = unwrap<PortfolioScoreSummary>("score");
  const portfolioBenchmark = unwrap<PortfolioBenchmarkSummary>("benchmark");
  const fundBenchmark = unwrap<FundVsBenchmarkSummary>("benchmark_funds");

  const investmentWithdrawal = unwrap<InvestmentWithdrawalResult>("investment_withdrawal");

  const allocationLoading = !isSectionSettled(sections.allocation);
  const stockHoldingsLoading = !isSectionSettled(sections.stock_holdings);
  const valuationLoading = !isSectionSettled(sections.valuation);
  const overlapLoading = !isSectionSettled(sections.overlap);
  const assetAllocationLoading = !isSectionSettled(sections.asset_allocation);
  const capAllocationLoading = !isSectionSettled(sections.cap_allocation);
  const terLoading = !isSectionSettled(sections.ter) || !isSectionSettled(sections.ter_direct_regular);
  const rankingLoading = !isSectionSettled(sections.category_ranking);
  const fundManagerLoading = !isSectionSettled(sections.fund_manager);
  const investmentWithdrawalLoading = !isSectionSettled(sections.investment_withdrawal);
  const benchmarkLoading =
    !isSectionSettled(sections.benchmark) || !isSectionSettled(sections.benchmark_funds);

  const [fundScores, setFundScores] = useState<FundScoresPayload | FundScoresUnavailable | null>(null);
  const [fundScoresLoading, setFundScoresLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setFundScoresLoading(true);
    fetchFundScores(scope)
      .then((res) => {
        if (!cancelled) setFundScores(res);
      })
      .catch(() => {
        if (!cancelled) setFundScores(null);
      })
      .finally(() => {
        if (!cancelled) setFundScoresLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [scope]);

  // S20 Modal State
  const [selectedSchemeId] = useState<string | null>(null);
  const [selectedSchemeName] = useState<string | undefined>(undefined);
  const [isModalOpen, setIsModalOpen] = useState(false);

  if (fetchError) {
    return (
      <div className="p-4 space-y-4 text-center">
        <div className="rounded-2xl border border-[var(--color-negative)]/30 bg-[var(--color-negative)]/5 p-5 space-y-2">
          <AlertCircle className="h-6 w-6 text-[var(--color-negative)] mx-auto" />
          <p className="text-xs font-bold text-[var(--color-ink)]">Analytics Load Error</p>
          <p className="text-[11px] text-[var(--color-text-secondary)]">{fetchError}</p>
        </div>
      </div>
    );
  }

  const totalValStr = allocation?.total_value || "0";

  return (
    <div className="space-y-6 pb-24 px-3 sm:px-4 pt-3 animate-in fade-in duration-200">
      {/* Mobile Header Card */}
      <div className="rounded-2xl border border-[var(--color-border)] bg-[var(--color-surface)] p-4 shadow-2xs space-y-3">
        <div className="flex items-center justify-end">
          <Badge variant="outline" className="text-[9px] px-1.5 py-0">
            Phase 1 & 2 Complete
          </Badge>
        </div>
        <div>
          <span className="text-[11px] text-[var(--color-text-secondary)] font-medium block">
            Portfolio Total Value
          </span>
          {allocationLoading ? (
            <Skeleton className="h-7 w-32 mt-1" />
          ) : (
            <span className="font-display text-2xl font-bold text-[var(--color-ink)] tabular-nums type-display">
              ₹{formatIndianCurrency(totalValStr)}
            </span>
          )}
        </div>
      </div>

      {hasFailedSection && (
        <div className="rounded-2xl border border-[var(--color-negative)]/30 bg-[var(--color-negative)]/5 p-4 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-[var(--color-negative)] flex-shrink-0" />
            <p className="text-[11px] text-[var(--color-text-secondary)]">
              Some sections failed to compute.
            </p>
          </div>
          <button
            type="button"
            onClick={retry}
            disabled={isRetrying}
            className="text-xs font-semibold text-[var(--color-accent)] disabled:opacity-40 inline-flex items-center gap-1.5"
          >
            <RefreshCw className="h-3 w-3" />
            {isRetrying ? "Retrying…" : "Retry"}
          </button>
        </div>
      )}

      {/* Section 1: Allocation */}
      <AllocationSection summary={allocation} isLoading={allocationLoading} />
      <StockHoldingsSection data={stockHoldings} isLoading={stockHoldingsLoading} />
      <CapAllocationSection data={capAllocation} isLoading={capAllocationLoading} />
      <AssetAllocationSection data={assetAllocation} isLoading={assetAllocationLoading} />
      <OverlapSection data={overlap} isLoading={overlapLoading} />
      <ValuationSection data={valuation} isLoading={valuationLoading} />

      {/* Section 2: TER & Cost */}
      <TerSection ter={ter} comparison={terComparison} isLoading={terLoading} />

      {/* Section 3: Category Ranking */}
      <CategoryRankingSection ranking={ranking} isLoading={rankingLoading} />
      <FundManagerSection data={fundManager} isLoading={fundManagerLoading} />

      {/* Section 4: Scorer */}
      {fundScoresLoading ? (
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-5 shadow-2xs space-y-3">
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-14 w-full rounded-lg" />
          <Skeleton className="h-14 w-full rounded-lg" />
        </div>
      ) : fundScores ? (
        inRouter ? (
          <MobileFundScoresRouted data={fundScores} />
        ) : (
          <MobileFundScores
            data={fundScores}
            onOpenFund={(schemeId) => {
              window.history.pushState({}, "", `/explore/funds/${schemeId}`);
              window.dispatchEvent(new PopStateEvent("popstate"));
            }}
          />
        )
      ) : null}

      {/* Section 5: Benchmark Comparison */}
      <BenchmarkSection
        portfolioBenchmark={portfolioBenchmark}
        fundBenchmark={fundBenchmark}
        isLoading={benchmarkLoading}
      />

      {/* Section 6: Investment & Withdrawal (attribute 14) */}
      <InvestmentWithdrawalSection data={investmentWithdrawal} isLoading={investmentWithdrawalLoading} />

      {/* S20 Modal */}
      <FundScoreDetailModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        schemeId={selectedSchemeId}
        schemeName={selectedSchemeName}
        initialData={scoreSummary?.funds.find((f) => f.scheme_id === selectedSchemeId) ?? null}
      />
    </div>
  );
}
