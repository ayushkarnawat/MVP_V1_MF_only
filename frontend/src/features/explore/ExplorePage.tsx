import { useId } from "react";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { PageLayout } from "@/shell/layout/PageLayout";
import { useAppNavigate } from "@/shell/nav/useAppNavigate";
import { useImport, useScope } from "@/shell/scope/ScopeContext";
import { FundSearchBox } from "./components/FundSearchBox";
import { PortfolioSection } from "./components/PortfolioSection";
import { StatementPrompt } from "./components/StatementPrompt";
import { exploreCopy, exploreHomeCopy } from "./exploreCopy";
import { formatDate } from "./exploreFormat";
import type { HomeFacts } from "./types";
import { useExploreSection } from "./useExploreSection";
import { useHomePortfolio } from "./useHomePortfolio";

const LEARN_ACCENTS = ["var(--c1)", "var(--c4)", "var(--c6)"] as const;

export function ExplorePage() {
  const { viewMode, memberId } = useScope();
  const { openImport } = useImport();
  const navigate = useAppNavigate();
  const scope = viewMode === "member" && memberId ? memberId : "family";
  const bannerHeadingId = useId();
  const countersLabelId = useId();
  const learnHeadingId = useId();

  // Same member-aware import entry as HomePage: a selected member's statement goes to that member.
  const onUpload = () => {
    if (viewMode === "member" && memberId) {
      openImport(memberId);
    } else {
      openImport();
    }
  };

  const facts = useExploreSection<HomeFacts>("/explore/home");
  const portfolio = useHomePortfolio(scope);

  const hasNoPortfolio =
    portfolio.status === "ready" && portfolio.data?.status === "no_portfolio";
  const isNotReady =
    portfolio.status === "ready" && portfolio.data?.status === "not_ready";

  const showFooter = facts.status === "ready" && !hasNoPortfolio;

  const learnSection = (
    <section
      aria-labelledby={learnHeadingId}
      style={{
        display: "grid",
        gap: "var(--space-3)",
        padding: "var(--space-4)",
        borderRadius: "var(--radius-lg)",
        border: "1px solid var(--ui-border)",
        background: "var(--ui-elevated)",
        color: "var(--ui-text)",
      }}
    >
      <h2
        id={learnHeadingId}
        style={{
          margin: 0,
          fontFamily: "var(--type-h2-font)",
          fontSize: "var(--type-h2-size)",
          fontWeight: "var(--type-h2-weight)",
          lineHeight: "var(--type-h2-line-height)",
          color: "var(--ui-text)",
        }}
      >
        {exploreCopy.learn}
      </h2>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
          gap: "var(--space-2)",
        }}
      >
        {exploreHomeCopy.learnLinks.map((item, index) => (
          <a
            key={item.title}
            data-testid="ex-home-learn-link"
            role="link"
            aria-disabled="true"
            style={{
              display: "grid",
              gap: "var(--space-1)",
              padding: "var(--space-3)",
              borderRadius: "var(--radius-md)",
              border: "1px solid var(--ui-border)",
              borderTopWidth: "var(--space-1)",
              borderTopColor: LEARN_ACCENTS[index % LEARN_ACCENTS.length],
              background: "var(--ui-elevated)",
              color: "var(--ui-text)",
              textDecoration: "none",
            }}
          >
            <strong
              style={{
                fontFamily: "var(--type-h2-font)",
                fontSize: "var(--type-body-size)",
                fontWeight: "var(--type-h1-weight)",
                lineHeight: "var(--type-body-line-height)",
              }}
            >
              {item.title}
            </strong>
            <small
              style={{
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {item.kind}
            </small>
          </a>
        ))}
      </div>
    </section>
  );

  const portfolioRegion =
    portfolio.status === "ready" && portfolio.data?.status === "ready" ? (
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
      <PageLayout title={exploreHomeCopy.headline}>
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
                {exploreHomeCopy.eyebrow}
              </span>
              <h2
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
                {exploreHomeCopy.headline}
              </h2>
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
            </div>

            <FundSearchBox onNavigate={navigate} />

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

          {learnSection}

          {portfolioRegion}

          {showFooter && facts.data?.latest_price_date && (
            <p
              data-testid="ex-home-footer"
              style={{
                margin: 0,
                fontSize: "var(--type-caption-size)",
                lineHeight: "var(--type-caption-line-height)",
                color: "var(--ui-text-muted)",
              }}
            >
              {exploreHomeCopy.footer(formatDate(facts.data.latest_price_date))}
            </p>
          )}
        </div>
      </PageLayout>
    </div>
  );
}

export default ExplorePage;
