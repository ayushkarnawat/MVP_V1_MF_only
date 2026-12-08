import { useId, useState } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { useAppNavigate } from "@/shell/nav/useAppNavigate";
import { useImport, useScope } from "@/shell/scope/ScopeContext";
import { CategoryCard } from "./components/CategoryCard";
import { CategoryGroupTabs } from "./components/CategoryGroupTabs";
import { EmptyState } from "./components/EmptyState";
import { FundSearchBox } from "./components/FundSearchBox";
import { PortfolioSection } from "./components/PortfolioSection";
import { StaleNotice } from "./components/StaleNotice";
import { StatementPrompt } from "./components/StatementPrompt";
import { TopFiveList } from "./components/TopFiveList";
import { exploreCopy, exploreHomeCopy, exploreHomeV3Copy } from "./exploreCopy";
import { formatDate } from "./exploreFormat";
import type { CategoriesResult, ExploreMeasure, HomeFacts, WatchlistResult } from "./types";
import { useExploreSection } from "./useExploreSection";
import { useHomePortfolio } from "./useHomePortfolio";

export function ExplorePage() {
  const { viewMode, memberId } = useScope();
  const { openImport } = useImport();
  const navigate = useAppNavigate();
  const scope = viewMode === "member" && memberId ? memberId : "family";
  const bannerHeadingId = useId();
  const countersLabelId = useId();

  const [measure, setMeasure] = useState<ExploreMeasure>("ret_3y");
  const [selectedGroup, setSelectedGroup] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [lastCategories, setLastCategories] = useState<CategoriesResult | null>(null);

  const onUpload = () => {
    if (viewMode === "member" && memberId) {
      openImport(memberId);
    } else {
      openImport();
    }
  };

  const facts = useExploreSection<HomeFacts>("/explore/home");
  const portfolio = useHomePortfolio(scope);
  const categories = useExploreSection<CategoriesResult>(
    `/explore/categories?plan=direct&measure=${measure}`,
  );
  const watchlist = useExploreSection<WatchlistResult>("/explore/watchlist");

  const handleMeasure = (nextMeasure: ExploreMeasure) => {
    if (categories.status === "ready" && categories.data) {
      setLastCategories(categories.data);
    }
    setMeasure(nextMeasure);
  };

  const hasNoPortfolio =
    portfolio.status === "ready" && portfolio.data?.status === "no_portfolio";
  const isNotReady =
    portfolio.status === "ready" && portfolio.data?.status === "not_ready";

  const activeCategories =
    categories.status === "ready" && categories.data
      ? categories.data
      : categories.status === "loading" && lastCategories
        ? lastCategories
        : null;
  const isMeasureBusy = categories.status === "loading" && lastCategories !== null;

  const activeGroup =
    activeCategories &&
    selectedGroup &&
    activeCategories.groups?.some((group) => group.key === selectedGroup)
      ? selectedGroup
      : (activeCategories?.groups?.[0]?.key ?? "");

  const visibleRows = activeCategories
    ? activeCategories.rows.filter(
        (row) => row.group === activeGroup && row.group !== "other",
      )
    : [];

  const activeCategory =
    visibleRows.find((row) => row.key === selectedCategory) ?? visibleRows[0] ?? null;

  const watchlistLabel =
    watchlist.status === "ready" && watchlist.data
      ? exploreHomeV3Copy.watchlistCount.replace("{count}", String(watchlist.data.rows.length))
      : exploreHomeV3Copy.watchlist;

  const portfolioRegion =
    hasNoPortfolio ? null : portfolio.status === "ready" && portfolio.data?.status === "ready" ? (
      <PortfolioSection portfolio={portfolio.data} />
    ) : portfolio.status !== "ready" ? (
      <section
        data-testid="ex-home-portfolio"
        style={{
          padding: "var(--space-4)",
          borderRadius: "var(--radius-lg)",
          border: "1px solid var(--ui-border)",
          background: "var(--ui-elevated)",
          color: "var(--ui-text)",
        }}
      >
        <SectionState
          status={portfolio.status}
          label={exploreCopy.portfolioContext}
          reason={portfolio.reason}
          onRetry={portfolio.retry}
        >
          {null}
        </SectionState>
      </section>
    ) : null;

  return (
    <div data-testid="ex-home-page">
      <section className="space-y-6 font-body text-[var(--shell-text)]">
        <div style={{ display: "grid", gap: "var(--space-3)" }}>
          <section
            data-testid="ex-home-banner"
            aria-labelledby={bannerHeadingId}
            style={{
              display: "grid",
              gap: "var(--space-3)",
              padding: "var(--space-6)",
              borderRadius: "var(--radius-lg)",
              border: "1px solid var(--ui-border)",
              background: "var(--ui-elevated)",
              color: "var(--ui-text)",
            }}
          >
            <div>
              <span
                style={{
                  display: "inline-block",
                  fontFamily: "var(--type-caption-font)",
                  fontSize: "var(--type-caption-size)",
                  fontWeight: "var(--type-h1-weight)",
                  lineHeight: "var(--type-caption-line-height)",
                  padding: "var(--space-1) var(--space-3)",
                  borderRadius: "999px",
                  background: "var(--pos-bg)",
                  color: "var(--pos-text)",
                  marginBottom: "var(--space-2)",
                }}
              >
                {exploreHomeV3Copy.eyebrow}
              </span>
              <h1
                id={bannerHeadingId}
                style={{
                  margin: 0,
                  fontFamily: "var(--type-h1-font)",
                  fontSize: "var(--type-h1-size)",
                  fontWeight: "var(--type-h1-weight)",
                  lineHeight: "var(--type-h1-line-height)",
                  color: "var(--ui-text)",
                }}
              >
                {exploreHomeV3Copy.headline}
              </h1>
              {hasNoPortfolio && (
                <p
                  style={{
                    margin: 0,
                    marginTop: "var(--space-2)",
                    fontFamily: "var(--type-body-font)",
                    fontSize: "var(--type-body-size)",
                    lineHeight: "var(--type-body-line-height)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  {exploreHomeCopy.subline}
                </p>
              )}
            </div>

            <FundSearchBox onNavigate={navigate} />

            {hasNoPortfolio && (
              <>
                <span id={countersLabelId} hidden>
                  {exploreHomeCopy.countersLabel}
                </span>
                <div
                  data-testid="ex-home-counters"
                  role="group"
                  aria-labelledby={countersLabelId}
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: "var(--space-6)",
                  }}
                >
                  {facts.status === "ready" && facts.data ? (
                    <>
                      <div>
                        <strong
                          style={{
                            display: "block",
                            fontFamily: "var(--type-data-large-font)",
                            fontSize: "var(--type-data-large-size)",
                            fontWeight: "var(--type-data-large-weight)",
                            lineHeight: "var(--type-data-large-line-height)",
                          }}
                        >
                          {facts.data.fund_houses}
                        </strong>
                        <small
                          style={{
                            fontSize: "var(--type-caption-size)",
                            lineHeight: "var(--type-caption-line-height)",
                            color: "var(--ui-text-muted)",
                          }}
                        >
                          {exploreHomeCopy.fundHouses}
                        </small>
                      </div>
                      <div>
                        <strong
                          style={{
                            display: "block",
                            fontFamily: "var(--type-data-large-font)",
                            fontSize: "var(--type-data-large-size)",
                            fontWeight: "var(--type-data-large-weight)",
                            lineHeight: "var(--type-data-large-line-height)",
                          }}
                        >
                          {facts.data.categories}
                        </strong>
                        <small
                          style={{
                            fontSize: "var(--type-caption-size)",
                            lineHeight: "var(--type-caption-line-height)",
                            color: "var(--ui-text-muted)",
                          }}
                        >
                          {exploreHomeCopy.categories}
                        </small>
                      </div>
                      {facts.data.latest_price_date && (
                        <div>
                          <strong
                            style={{
                              display: "block",
                              fontFamily: "var(--type-data-large-font)",
                              fontSize: "var(--type-data-large-size)",
                              fontWeight: "var(--type-data-large-weight)",
                              lineHeight: "var(--type-data-large-line-height)",
                            }}
                          >
                            {exploreHomeCopy.daily}
                          </strong>
                          <small
                            style={{
                              fontSize: "var(--type-caption-size)",
                              lineHeight: "var(--type-caption-line-height)",
                              color: "var(--ui-text-muted)",
                            }}
                          >
                            {exploreHomeCopy.pricesAsOf(
                              formatDate(facts.data.latest_price_date),
                            )}
                          </small>
                        </div>
                      )}
                    </>
                  ) : null}
                </div>
              </>
            )}
          </section>

          {hasNoPortfolio && <StatementPrompt onUpload={onUpload} />}

          {isNotReady && (
            <p
              style={{
                margin: 0,
                fontSize: "var(--type-body-size)",
                lineHeight: "var(--type-body-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {exploreCopy.fitMessages.stillAnalysing}
            </p>
          )}

          {activeCategories ? (
            <>
              {activeCategories.stale && activeCategories.as_of && (
                <StaleNotice asOf={activeCategories.as_of} />
              )}

              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  alignItems: "center",
                  gap: "var(--space-2)",
                }}
              >
                <div data-testid="ex-home-groups">
                  <CategoryGroupTabs
                    groups={activeCategories.groups}
                    value={activeGroup}
                    onChange={(nextGroup) => {
                      setSelectedGroup(nextGroup);
                      setSelectedCategory(null);
                    }}
                  />
                </div>
                <button
                  type="button"
                  data-testid="ex-home-watchlist"
                  onClick={() => navigate("/explore/watchlist")}
                  className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)] hover:bg-[var(--ui-row-hover)]"
                  style={{
                    marginLeft: "auto",
                    padding: "var(--space-2) var(--space-3)",
                    borderRadius: "var(--radius-sm)",
                    border: "1px solid var(--ui-border)",
                    background: "var(--ui-elevated)",
                    color: "var(--ui-text)",
                    fontFamily: "var(--type-body-medium-font)",
                    fontSize: "var(--type-body-size)",
                    fontWeight: "var(--type-h2-weight)",
                    whiteSpace: "nowrap",
                    cursor: "pointer",
                  }}
                >
                  {watchlistLabel}
                </button>
              </div>

              {visibleRows.length === 0 ? (
                <div data-testid="ex-home-empty">
                  <EmptyState
                    title={exploreHomeV3Copy.emptyTitle}
                    description={exploreHomeV3Copy.emptyDescription}
                  />
                </div>
              ) : (
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "minmax(0, 1.6fr) minmax(0, 1fr)",
                    gap: "var(--space-3)",
                    alignItems: "start",
                  }}
                >
                  <div
                    data-testid="ex-home-tiles"
                    style={{
                      display: "grid",
                      gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
                      gap: "var(--space-2)",
                      alignContent: "start",
                    }}
                  >
                    {visibleRows.map((category) => (
                      <CategoryCard
                        key={category.key}
                        category={category}
                        selected={category.key === activeCategory?.key}
                        onSelect={setSelectedCategory}
                        heldCount={category.held_count}
                      />
                    ))}
                  </div>
                  {activeCategory && (
                    <TopFiveList
                      category={activeCategory}
                      measure={measure}
                      onMeasure={handleMeasure}
                      asOf={activeCategories.as_of}
                      busy={isMeasureBusy}
                    />
                  )}
                </div>
              )}
            </>
          ) : (
            <SectionState
              status={categories.status}
              label={exploreHomeV3Copy.section}
              reason={categories.reason}
              onRetry={categories.retry}
            >
              {null}
            </SectionState>
          )}

          {portfolioRegion}
        </div>
      </section>
    </div>
  );
}

export default ExplorePage;
